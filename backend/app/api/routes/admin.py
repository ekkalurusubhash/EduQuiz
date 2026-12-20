from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_admin
from app.core.security import hash_password
from app.models import ClassSubject, Question, QuizAttempt, User
from app.schemas import AttemptDetail, AttemptRead, DashboardStats, QuestionCreate, QuestionRead, QuestionUpdate, StudentSummary, SubjectCreate, SubjectRead, SubjectUpdate, UserRead
from app.services.attempts import attempt_detail, attempt_read
from app.services.quiz_categories import FUN_CATEGORIES

router = APIRouter(prefix="/api/admin", tags=["administration"])


@router.get("/stats", response_model=DashboardStats)
def dashboard_stats(db: Session = Depends(get_db), _: User = Depends(require_admin)) -> DashboardStats:
    return DashboardStats(
        student_count=db.scalar(select(func.count(User.id)).where(User.role == "student", User.is_active.is_(True))) or 0,
        subject_count=db.scalar(select(func.count(ClassSubject.id)).where(ClassSubject.name.not_in(FUN_CATEGORIES))) or 0,
        question_count=db.scalar(select(func.count(Question.id))) or 0,
        attempt_count=db.scalar(select(func.count(QuizAttempt.id)).where(QuizAttempt.completed_at.is_not(None))) or 0,
    )


@router.get("/subjects", response_model=list[SubjectRead])
def list_subjects(db: Session = Depends(get_db), _: User = Depends(require_admin)) -> list[SubjectRead]:
    rows = db.execute(select(ClassSubject, func.count(Question.id)).outerjoin(Question).where(ClassSubject.name.not_in(FUN_CATEGORIES)).group_by(ClassSubject.id).order_by(ClassSubject.class_level, ClassSubject.name)).all()
    return [SubjectRead(id=s.id, class_level=s.class_level, name=s.name, description=s.description, question_count=count) for s, count in rows]


@router.post("/subjects", response_model=SubjectRead, status_code=status.HTTP_201_CREATED)
def create_subject(payload: SubjectCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> SubjectRead:
    if payload.name in FUN_CATEGORIES:
        raise HTTPException(status_code=422, detail="Fun learning categories are managed by the application.")
    subject = ClassSubject(**payload.model_dump())
    db.add(subject)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Could not create subject. A subject with this class and name may already exist.")
    db.refresh(subject)
    return SubjectRead(id=subject.id, class_level=subject.class_level, name=subject.name, description=subject.description, question_count=0)


@router.patch("/subjects/{subject_id}", response_model=SubjectRead)
def update_subject(subject_id: int, payload: SubjectUpdate, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> SubjectRead:
    subject = db.get(ClassSubject, subject_id)
    if subject is None:
        raise HTTPException(status_code=404, detail="Subject not found.")
    if subject.name in FUN_CATEGORIES:
        raise HTTPException(status_code=409, detail="Fun learning categories cannot be edited.")
    changes = payload.model_dump(exclude_unset=True)
    if any(value is None for value in changes.values()):
        raise HTTPException(status_code=422, detail="Subject fields cannot be null.")
    if changes.get("name") in FUN_CATEGORIES:
        raise HTTPException(status_code=422, detail="Fun learning categories are managed by the application.")
    for field, value in changes.items():
        setattr(subject, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A subject with this name already exists for that class.") from exc
    db.refresh(subject)
    return SubjectRead(id=subject.id, class_level=subject.class_level, name=subject.name, description=subject.description, question_count=len(subject.questions))


@router.delete("/subjects/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subject(subject_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> None:
    subject = db.get(ClassSubject, subject_id)
    if subject is None:
        raise HTTPException(status_code=404, detail="Subject not found.")
    if subject.name in FUN_CATEGORIES:
        raise HTTPException(status_code=409, detail="Fun learning categories cannot be removed.")
    if db.scalar(select(QuizAttempt.id).where(QuizAttempt.subject_id == subject_id).limit(1)):
        raise HTTPException(status_code=409, detail="This subject has quiz history and cannot be removed.")
    db.delete(subject)
    db.commit()


@router.get("/questions", response_model=list[QuestionRead])
def list_questions(db: Session = Depends(get_db), _: User = Depends(require_admin)) -> list[QuestionRead]:
    return [QuestionRead.model_validate(item) for item in db.scalars(select(Question).order_by(Question.id)).all()]


@router.post("/questions", response_model=QuestionRead, status_code=status.HTTP_201_CREATED)
def create_question(payload: QuestionCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> QuestionRead:
    subject = db.get(ClassSubject, payload.subject_id)
    if subject is None:
        raise HTTPException(status_code=404, detail="Subject not found.")
    if subject.name in FUN_CATEGORIES:
        raise HTTPException(status_code=422, detail="Fun learning questions are generated by AI and cannot be saved to the question bank.")
    if payload.correct_answer not in payload.options:
        raise HTTPException(status_code=422, detail="The correct answer must match one of the options.")
    question = Question(**payload.model_dump())
    db.add(question)
    db.commit()
    db.refresh(question)
    return QuestionRead.model_validate(question)


@router.patch("/questions/{question_id}", response_model=QuestionRead)
def update_question(question_id: int, payload: QuestionUpdate, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> QuestionRead:
    question = db.get(Question, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found.")
    changes = payload.model_dump(exclude_unset=True)
    if any(value is None for value in changes.values()):
        raise HTTPException(status_code=422, detail="Question fields cannot be null.")
    if "subject_id" in changes:
        subject = db.get(ClassSubject, changes["subject_id"])
        if subject is None:
            raise HTTPException(status_code=404, detail="Subject not found.")
        if subject.name in FUN_CATEGORIES:
            raise HTTPException(status_code=422, detail="Fun learning questions are generated by AI and cannot be saved to the question bank.")
    final_options = changes.get("options", question.options)
    final_answer = changes.get("correct_answer", question.correct_answer)
    if final_answer not in final_options:
        raise HTTPException(status_code=422, detail="The correct answer must match one of the options.")
    for field, value in changes.items():
        setattr(question, field, value)
    db.commit()
    db.refresh(question)
    return QuestionRead.model_validate(question)


@router.delete("/questions/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_question(question_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> None:
    question = db.get(Question, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found.")
    db.delete(question)
    db.commit()


@router.get("/students", response_model=list[StudentSummary])
def list_students(db: Session = Depends(get_db), _: User = Depends(require_admin)) -> list[StudentSummary]:
    rows = db.execute(select(User, func.count(QuizAttempt.id)).outerjoin(QuizAttempt).where(User.role == "student").group_by(User.id).order_by(User.name)).all()
    return [StudentSummary(**UserRead.model_validate(user).model_dump(), attempt_count=count) for user, count in rows]


@router.patch("/students/{student_id}/status", response_model=UserRead)
def toggle_student(student_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> UserRead:
    student = db.get(User, student_id)
    if student is None or student.role != "student":
        raise HTTPException(status_code=404, detail="Student not found.")
    student.is_active = not student.is_active
    db.commit()
    db.refresh(student)
    return UserRead.model_validate(student)


@router.get("/students/{student_id}/history", response_model=list[AttemptRead])
def student_history(student_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> list[AttemptRead]:
    student = db.get(User, student_id)
    if student is None or student.role != "student":
        raise HTTPException(status_code=404, detail="Student not found.")
    attempts = db.scalars(
        select(QuizAttempt)
        .where(QuizAttempt.student_id == student_id, QuizAttempt.completed_at.is_not(None))
        .order_by(QuizAttempt.completed_at.desc())
    ).all()
    return [attempt_read(attempt) for attempt in attempts]


@router.get("/students/{student_id}/history/{attempt_id}", response_model=AttemptDetail)
def student_attempt_detail(
    student_id: int,
    attempt_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> AttemptDetail:
    attempt = db.get(QuizAttempt, attempt_id)
    if attempt is None or attempt.student_id != student_id or attempt.completed_at is None:
        raise HTTPException(status_code=404, detail="Quiz history entry not found for this student.")
    return attempt_detail(attempt, include_student=True)
