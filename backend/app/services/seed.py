from secrets import token_urlsafe

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.models import ClassSubject, User
from app.services.quiz_categories import FUN_CATEGORIES

DEMO_STUDENT_EMAIL = "demo.student@example.com"
DEMO_STUDENT_NAME = "EduQuiz Demo Student"
DEMO_STUDENT_CLASS_LEVEL = 5

SUBJECTS = {
    "Mathematics": "Numbers, patterns, shapes, and problem solving.",
    "Science": "Explore living things, materials, energy, and our planet.",
    "English": "Build reading, vocabulary, grammar, and writing skills.",
    "Social Studies": "Learn about people, places, history, and communities.",
    "Computer Science": "Practice digital literacy, logic, and computational thinking.",
}


def seed_database(db: Session) -> None:
    demo_student = db.scalar(select(User).where(User.email == DEMO_STUDENT_EMAIL))
    if demo_student is None:
        db.add(
            User(
                name=DEMO_STUDENT_NAME,
                email=DEMO_STUDENT_EMAIL,
                password_hash=hash_password(token_urlsafe(48)),
                role="student",
                class_level=DEMO_STUDENT_CLASS_LEVEL,
            )
        )

    admin = db.scalar(select(User).where(User.email == "admin@brightclass.com"))
    if admin is None:
        db.add(
            User(
                name="Quiz Administrator",
                email="admin@brightclass.com",
                password_hash=hash_password(settings.admin_password),
                role="admin",
            )
        )
    elif not verify_password(settings.admin_password, admin.password_hash):
        admin.password_hash = hash_password(settings.admin_password)

    definitions = {**SUBJECTS, **FUN_CATEGORIES}
    for level in range(1, 11):
        for name, description in definitions.items():
            subject = db.scalar(
                select(ClassSubject).where(
                    ClassSubject.class_level == level,
                    ClassSubject.name == name,
                )
            )
            if subject is None:
                db.add(ClassSubject(class_level=level, name=name, description=description))
    db.commit()
