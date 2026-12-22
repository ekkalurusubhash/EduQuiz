import unittest
from datetime import timedelta
from unittest.mock import patch

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, inspect, select, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.api.routes import admin, auth, student
from app.core.database import Base
from app.core.migrations import migrate_quiz_attempts
from app.core.security import create_access_token, hash_password, verify_password
from app.models import ClassSubject, Question, QuizAttempt, User
from app.services.quiz_categories import FUN_CATEGORIES
from app.services.quiz_session_store import QuizSessionStore, quiz_session_store
from app.services.seed import (
    DEMO_STUDENT_CLASS_LEVEL,
    DEMO_STUDENT_EMAIL,
    DEMO_STUDENT_NAME,
    SUBJECTS,
    seed_database,
)


class QuizLifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.session_factory = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        with self.session_factory() as db:
            seed_database(db)
            self.student = User(
                name="Demo Student",
                email="student@brightclass.com",
                password_hash=hash_password("Student123!"),
                role="student",
                class_level=5,
            )
            db.add(self.student)
            db.commit()
            self.subject = db.scalar(
                select(ClassSubject).where(ClassSubject.class_level == 5, ClassSubject.name == "Mathematics")
            )
            self.fun_category = db.scalar(
                select(ClassSubject).where(ClassSubject.class_level == 5, ClassSubject.name == "Tables")
            )
            self.student_id = self.student.id
            self.subject_id = self.subject.id
            self.fun_category_id = self.fun_category.id
            self.admin_user = db.scalar(select(User).where(User.email == "admin@brightclass.com"))
            self.admin_id = self.admin_user.id

        self.app = FastAPI()
        self.app.include_router(auth.router)
        self.app.include_router(student.router)
        self.app.include_router(admin.router)

        def override_get_db():
            db = self.session_factory()
            try:
                yield db
            finally:
                db.close()

        self.app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(self.app)
        self.student_headers = {
            "Authorization": f"Bearer {create_access_token(str(self.student_id))}",
        }
        self.admin_headers = {
            "Authorization": f"Bearer {create_access_token(str(self.admin_id))}",
        }
        self.generation_calls: list[tuple[int, str, int, str | None]] = []
        quiz_session_store.clear()
        self.generator_patch = patch(
            "app.api.routes.student.generate_quiz_questions",
            side_effect=self.generate_questions,
        )
        self.generator_patch.start()

    def tearDown(self) -> None:
        self.generator_patch.stop()
        quiz_session_store.clear()
        self.client.close()
        self.engine.dispose()

    def generate_questions(
        self,
        class_level: int,
        subject: str,
        count: int,
        *,
        category: str | None = None,
    ) -> list[dict[str, object]]:
        self.generation_calls.append((class_level, subject, count, category))
        return [
            {
                "question_text": f"Generated question {index + 1} about {category or subject}?",
                "options": [f"option-{index}-{choice}" for choice in range(4)],
                "correct_option_index": 2,
                "explanation": f"Explanation for question {index + 1}.",
                "topic": category or subject,
            }
            for index in range(count)
        ]

    def test_seed_creates_demo_admin_and_class_metadata_without_question_bank(self) -> None:
        engine = create_engine("sqlite://", poolclass=StaticPool)
        Base.metadata.create_all(bind=engine)
        factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
        try:
            with factory() as db:
                seed_database(db)
                self.assertEqual(db.scalar(select(func.count(Question.id))), 0)
                self.assertEqual(
                    db.scalar(select(func.count(ClassSubject.id)).where(ClassSubject.name.in_(SUBJECTS))),
                    10 * len(SUBJECTS),
                )
                self.assertEqual(
                    db.scalar(select(func.count(ClassSubject.id)).where(ClassSubject.name.in_(FUN_CATEGORIES))),
                    10 * len(FUN_CATEGORIES),
                )
                self.assertIsNone(db.scalar(select(User.id).where(User.email == "student@brightclass.com")))
                demo_student = db.scalar(select(User).where(User.email == DEMO_STUDENT_EMAIL))
                self.assertEqual(demo_student.name, DEMO_STUDENT_NAME)
                self.assertEqual(demo_student.role, "student")
                self.assertEqual(demo_student.class_level, DEMO_STUDENT_CLASS_LEVEL)
                original_demo_password_hash = demo_student.password_hash
                admin_user = db.scalar(select(User).where(User.email == "admin@brightclass.com"))
                self.assertTrue(verify_password("Admin123!", admin_user.password_hash))

                with patch("app.services.seed.settings.admin_password", "deployment-admin-password"):
                    seed_database(db)

                db.refresh(admin_user)
                db.refresh(demo_student)
                self.assertTrue(verify_password("deployment-admin-password", admin_user.password_hash))
                self.assertFalse(verify_password("Admin123!", admin_user.password_hash))
                self.assertEqual(demo_student.password_hash, original_demo_password_hash)
        finally:
            engine.dispose()

    def test_demo_login_issues_student_token_without_returning_credentials(self) -> None:
        response = self.client.post("/api/auth/demo")
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["user"]["email"], DEMO_STUDENT_EMAIL)
        self.assertEqual(payload["user"]["name"], DEMO_STUDENT_NAME)
        self.assertEqual(payload["user"]["role"], "student")
        self.assertEqual(payload["user"]["class_level"], DEMO_STUDENT_CLASS_LEVEL)
        self.assertNotIn("password", payload)
        self.assertNotIn("password_hash", payload)

        protected_response = self.client.get(
            "/api/student/classes",
            headers={"Authorization": f"Bearer {payload['access_token']}"},
        )
        self.assertEqual(protected_response.status_code, 200)

        with self.session_factory() as db:
            demo_student = db.scalar(select(User).where(User.email == DEMO_STUDENT_EMAIL))
            original_password_hash = demo_student.password_hash
            demo_student.is_active = False
            db.commit()

        disabled = self.client.post("/api/auth/demo")
        self.assertEqual(disabled.status_code, 403)

        with self.session_factory() as db:
            demo_student = db.scalar(select(User).where(User.email == DEMO_STUDENT_EMAIL))
            self.assertEqual(demo_student.password_hash, original_password_hash)
    def test_quiz_is_ephemeral_until_submit_and_snapshot_is_available_in_both_histories(self) -> None:
        with self.session_factory() as db:
            self.assertEqual(db.scalar(select(func.count(Question.id))), 0)
            self.assertEqual(db.scalar(select(func.count(QuizAttempt.id))), 0)

        response = self.client.post(
            "/api/student/quiz/start",
            headers=self.student_headers,
            json={"subject_id": self.subject_id, "question_count": 10},
        )
        self.assertEqual(response.status_code, 200, response.text)
        session_data = response.json()
        self.assertEqual(len(session_data["questions"]), 10)
        self.assertNotIn("correct_option_index", response.text)
        self.assertNotIn("correct_answer", response.text)
        self.assertNotIn("explanation", response.text)
        self.assertEqual(self.generation_calls[-1], (5, "Mathematics", 10, None))

        with self.session_factory() as db:
            self.assertEqual(db.scalar(select(func.count(QuizAttempt.id))), 0)
            self.assertEqual(db.scalar(select(func.count(Question.id))), 0)

        active = quiz_session_store.get(session_data["session_id"], self.student_id)
        self.assertIsNotNone(active)
        answers = {str(item["index"]): item["correct_option_index"] for item in active["questions"]}
        submitted = self.client.post(
            "/api/student/quiz/submit",
            headers=self.student_headers,
            json={"session_id": session_data["session_id"], "answers": answers},
        )
        self.assertEqual(submitted.status_code, 200, submitted.text)
        result = submitted.json()
        self.assertEqual(result["score"], 10)
        self.assertEqual(result["percentage"], 100)
        self.assertTrue(result["passed"])
        self.assertEqual(len(result["questions"]), 10)
        self.assertTrue(
            all(
                len(question["options"]) == 4
                and question["selected_answer"] == question["correct_answer"]
                and question["topic"]
                and question["explanation"]
                for question in result["questions"]
            )
        )

        with self.session_factory() as db:
            attempt = db.scalar(select(QuizAttempt))
            self.assertEqual(attempt.student_id, self.student_id)
            self.assertEqual(attempt.total, 10)
            self.assertEqual(attempt.percentage, 100)
            self.assertEqual(len(attempt.snapshot), 10)
            self.assertEqual(attempt.session_id, session_data["session_id"])

        self.assertEqual(len(self.client.get("/api/student/quiz/history", headers=self.student_headers).json()), 1)
        student_detail = self.client.get(f"/api/student/quiz/history/{result['id']}", headers=self.student_headers)
        self.assertEqual(student_detail.status_code, 200)
        self.assertEqual(len(student_detail.json()["questions"]), 10)

        admin_detail = self.client.get(
            f"/api/admin/students/{self.student_id}/history/{result['id']}",
            headers=self.admin_headers,
        )
        self.assertEqual(admin_detail.status_code, 200)
        self.assertEqual(admin_detail.json()["student_name"], "Demo Student")
        self.assertEqual(len(admin_detail.json()["questions"]), 10)

    def test_fun_categories_are_metadata_and_use_fresh_ai_generation(self) -> None:
        listed = self.client.get(
            "/api/student/fun-categories?class_level=5",
            headers=self.student_headers,
        )
        self.assertEqual(listed.status_code, 200)
        self.assertEqual({item["name"] for item in listed.json()}, set(FUN_CATEGORIES))
        self.assertNotIn(
            "Tables",
            {item["name"] for item in self.client.get("/api/student/subjects?class_level=5", headers=self.student_headers).json()},
        )

        response = self.client.post(
            "/api/student/quiz/start",
            headers=self.student_headers,
            json={"subject_id": self.fun_category_id, "question_count": 10},
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["subject"], "Tables")
        self.assertEqual(self.generation_calls[-1][0], 5)
        self.assertEqual(self.generation_calls[-1][2:], (10, "Tables"))
        with self.session_factory() as db:
            self.assertEqual(db.scalar(select(func.count(Question.id))), 0)
            self.assertEqual(db.scalar(select(func.count(QuizAttempt.id))), 0)

    def test_answer_feedback_is_ephemeral_and_does_not_expose_correct_answer(self) -> None:
        started = self.client.post(
            "/api/student/quiz/start",
            headers=self.student_headers,
            json={"subject_id": self.subject_id, "question_count": 10},
        )
        self.assertEqual(started.status_code, 200, started.text)
        session_id = started.json()["session_id"]

        checked = self.client.post(
            "/api/student/quiz/check-answer",
            headers=self.student_headers,
            json={
                "session_id": session_id,
                "question_id": 0,
                "selected_option_index": 0,
            },
        )
        self.assertEqual(checked.status_code, 200, checked.text)
        self.assertEqual(checked.json(), {"is_correct": False})

        retry = self.client.post(
            "/api/student/quiz/check-answer",
            headers=self.student_headers,
            json={
                "session_id": session_id,
                "question_id": 0,
                "selected_option_index": 0,
            },
        )
        self.assertEqual(retry.status_code, 200)
        self.assertEqual(retry.json(), {"is_correct": False})

        changed_answer = self.client.post(
            "/api/student/quiz/check-answer",
            headers=self.student_headers,
            json={
                "session_id": session_id,
                "question_id": 0,
                "selected_option_index": 2,
            },
        )
        self.assertEqual(changed_answer.status_code, 409)

        invalid_question = self.client.post(
            "/api/student/quiz/check-answer",
            headers=self.student_headers,
            json={
                "session_id": session_id,
                "question_id": 10,
                "selected_option_index": 0,
            },
        )
        self.assertEqual(invalid_question.status_code, 422)

        with self.session_factory() as db:
            self.assertEqual(db.scalar(select(func.count(QuizAttempt.id))), 0)
            self.assertEqual(db.scalar(select(func.count(Question.id))), 0)

    def test_ai_unavailable_returns_service_unavailable_without_fallback(self) -> None:
        with patch(
            "app.api.routes.student.generate_quiz_questions",
            side_effect=HTTPException(status_code=503, detail="AI quiz generation is currently unavailable."),
        ):
            response = self.client.post(
                "/api/student/quiz/start",
                headers=self.student_headers,
                json={"subject_id": self.subject_id, "question_count": 10},
            )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(len(quiz_session_store._sessions), 0)
        with self.session_factory() as db:
            self.assertEqual(db.scalar(select(func.count(Question.id))), 0)
            self.assertEqual(db.scalar(select(func.count(QuizAttempt.id))), 0)

    def test_session_is_private_to_owner_and_expires(self) -> None:
        store = QuizSessionStore(ttl_minutes=1)
        session = store.create(
            user_id=7,
            class_level=1,
            subject_id=1,
            subject_name="Mathematics",
            questions=[],
        )
        self.assertIsNone(store.get(session["session_id"], 8))
        with store._lock:
            store._sessions[session["session_id"]]["created_at"] -= timedelta(minutes=2)
        self.assertIsNone(store.get(session["session_id"], 7))

    def test_existing_attempt_schema_migrates_user_id_and_percentage(self) -> None:
        engine = create_engine("sqlite://", poolclass=StaticPool)
        try:
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "CREATE TABLE quiz_attempts ("
                        "id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, completed_at DATETIME NULL)"
                    )
                )
                connection.execute(text("INSERT INTO quiz_attempts (user_id) VALUES (7)"))

            migrate_quiz_attempts(engine)
            columns = {column["name"] for column in inspect(engine).get_columns("quiz_attempts")}
            self.assertIn("student_id", columns)
            self.assertNotIn("user_id", columns)
            self.assertIn("percentage", columns)
            with engine.connect() as connection:
                self.assertEqual(connection.scalar(text("SELECT COUNT(*) FROM quiz_attempts")), 0)
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
