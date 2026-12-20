import unittest
from datetime import timedelta
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.api.routes import admin, student
from app.core.database import Base
from app.core.security import create_access_token, verify_password
from app.models import ClassSubject, Question, QuizAttempt, User
from app.services.quiz_session_store import QuizSessionStore, quiz_session_store
from app.services.seed import seed_database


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
            self.student = db.scalar(select(User).where(User.email == "student@brightclass.com"))
            self.admin_user = db.scalar(select(User).where(User.email == "admin@brightclass.com"))
            self.subject = db.scalar(
                select(ClassSubject).where(ClassSubject.class_level == 5, ClassSubject.name == "Mathematics")
            )
            self.student_id = self.student.id
            self.admin_id = self.admin_user.id
            self.subject_id = self.subject.id

        self.app = FastAPI()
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
        quiz_session_store.clear()
        self.generator_patch = patch(
            "app.api.routes.student.generate_quiz_questions",
            side_effect=lambda _class_level, _subject, count, fallback: fallback[:count],
        )
        self.generator_patch.start()

    def tearDown(self) -> None:
        self.generator_patch.stop()
        quiz_session_store.clear()
        self.client.close()
        self.engine.dispose()

    def test_seed_uses_configured_admin_password_for_existing_account(self) -> None:
        with self.session_factory() as db:
            admin = db.get(User, self.admin_id)
            self.assertTrue(verify_password("Admin123!", admin.password_hash))

            with patch("app.services.seed.settings.admin_password", "deployment-admin-password"):
                seed_database(db)

            db.refresh(admin)
            self.assertTrue(verify_password("deployment-admin-password", admin.password_hash))
            self.assertFalse(verify_password("Admin123!", admin.password_hash))

    def test_quiz_is_ephemeral_until_submit_and_snapshot_is_available_in_both_histories(self) -> None:
        with self.session_factory() as db:
            question_count = db.scalar(select(func.count(Question.id)).where(Question.subject_id == self.subject_id))
            self.assertGreaterEqual(question_count, 10)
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

        with self.session_factory() as db:
            self.assertEqual(db.scalar(select(func.count(QuizAttempt.id))), 0)
            questions_before_submit = db.scalar(select(func.count(Question.id)).where(Question.subject_id == self.subject_id))
            self.assertEqual(questions_before_submit, question_count)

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
            self.assertEqual(attempt.total, 10)
            self.assertEqual(len(attempt.snapshot), 10)
            self.assertEqual(attempt.session_id, session_data["session_id"])

        self.assertEqual(len(self.client.get("/api/student/quiz/history", headers=self.student_headers).json()), 1)
        student_detail = self.client.get(f"/api/student/quiz/history/{result['id']}", headers=self.student_headers)
        self.assertEqual(student_detail.status_code, 200)
        self.assertEqual(len(student_detail.json()["questions"]), 10)

        admin_history = self.client.get(
            f"/api/admin/students/{self.student_id}/history",
            headers=self.admin_headers,
        )
        self.assertEqual(admin_history.status_code, 200)
        admin_detail = self.client.get(
            f"/api/admin/students/{self.student_id}/history/{result['id']}",
            headers=self.admin_headers,
        )
        self.assertEqual(admin_detail.status_code, 200)
        self.assertEqual(admin_detail.json()["student_name"], "Demo Student")
        self.assertEqual(len(admin_detail.json()["questions"]), 10)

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


if __name__ == "__main__":
    unittest.main()
