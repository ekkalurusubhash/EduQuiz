from copy import deepcopy
from datetime import datetime, timedelta, timezone
from threading import Event, Lock, Thread
from typing import Any, Literal
from uuid import uuid4

from app.core.config import settings

AnswerCheckError = Literal["not_found", "invalid_question", "already_checked"]


class QuizSessionStore:
    def __init__(self, ttl_minutes: int = 60) -> None:
        self._ttl = timedelta(minutes=ttl_minutes)
        self._sessions: dict[str, dict[str, Any]] = {}
        self._lock = Lock()
        self._stop = Event()
        self._cleanup_thread = Thread(target=self._cleanup_loop, name="quiz-session-cleanup", daemon=True)
        self._cleanup_thread.start()

    def create(
        self,
        *,
        user_id: int,
        class_level: int,
        subject_id: int,
        subject_name: str,
        questions: list[dict[str, Any]],
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        session_id = str(uuid4())
        session = {
            "session_id": session_id,
            "user_id": user_id,
            "class_level": class_level,
            "subject_id": subject_id,
            "subject_name": subject_name,
            "created_at": now,
            "questions": deepcopy(questions),
            "checked_answers": {},
        }
        with self._lock:
            self._cleanup_expired_locked(now)
            self._sessions[session_id] = session
        return deepcopy(session)

    def get(self, session_id: str, user_id: int) -> dict[str, Any] | None:
        now = datetime.now(timezone.utc)
        with self._lock:
            self._cleanup_expired_locked(now)
            session = self._sessions.get(session_id)
            if session is None or session["user_id"] != user_id:
                return None
            return deepcopy(session)

    def claim(self, session_id: str, user_id: int) -> dict[str, Any] | None:
        now = datetime.now(timezone.utc)
        with self._lock:
            self._cleanup_expired_locked(now)
            session = self._sessions.get(session_id)
            if session is None or session["user_id"] != user_id:
                return None
            return deepcopy(self._sessions.pop(session_id))

    def check_answer(
        self,
        session_id: str,
        user_id: int,
        question_index: int,
        selected_option_index: int,
    ) -> tuple[bool | None, AnswerCheckError | None]:
        now = datetime.now(timezone.utc)
        with self._lock:
            self._cleanup_expired_locked(now)
            session = self._sessions.get(session_id)
            if session is None or session["user_id"] != user_id:
                return None, "not_found"

            question = next(
                (item for item in session["questions"] if item["index"] == question_index),
                None,
            )
            if question is None or selected_option_index >= len(question["options"]):
                return None, "invalid_question"

            checked_answers = session["checked_answers"]
            previous_choice = checked_answers.get(question_index)
            if previous_choice is not None:
                if previous_choice != selected_option_index:
                    return None, "already_checked"
                return previous_choice == question["correct_option_index"], None

            checked_answers[question_index] = selected_option_index
            return selected_option_index == question["correct_option_index"], None

    def restore(self, session: dict[str, Any]) -> None:
        with self._lock:
            self._cleanup_expired_locked(datetime.now(timezone.utc))
            if datetime.now(timezone.utc) - session["created_at"] < self._ttl:
                self._sessions.setdefault(session["session_id"], deepcopy(session))

    def clear(self) -> None:
        with self._lock:
            self._sessions.clear()

    def _cleanup_expired_locked(self, now: datetime) -> None:
        cutoff = now - self._ttl
        expired = [session_id for session_id, session in self._sessions.items() if session["created_at"] <= cutoff]
        for session_id in expired:
            del self._sessions[session_id]

    def _cleanup_loop(self) -> None:
        interval = min(self._ttl.total_seconds(), 60)
        while not self._stop.wait(interval):
            with self._lock:
                self._cleanup_expired_locked(datetime.now(timezone.utc))
quiz_session_store = QuizSessionStore(settings.quiz_session_ttl_minutes)
