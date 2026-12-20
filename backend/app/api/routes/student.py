from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models import ClassSubject, QuizAttempt, User
from app.schemas import (
    AttemptDetail,
    AttemptRead,
    QuizAnswerCheckRequest,
    QuizAnswerCheckResponse,
    QuizQuestion,
    QuizQuestionSnapshot,
    QuizResult,
    QuizStartRequest,
    QuizStartResponse,
    QuizSubmitRequest,
    SubjectRead,
)
from app.services.ai_generator import generate_quiz_questions
from app.services.attempts import PASS_PERCENTAGE, attempt_detail, attempt_read
from app.services.quiz_categories import FUN_CATEGORIES
from app.services.quiz_session_store import quiz_session_store

router = APIRouter(prefix="/api/student", tags=["student"])


@router.get("/classes", response_model=list[int])
def classes(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[int]:
    del user
    return list(db.scalars(select(ClassSubject.class_level).distinct().order_by(ClassSubject.class_level)).all())


@router.get("/subjects", response_model=list[SubjectRead])
def subjects(class_level: int = Query(ge=1, le=10), db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[SubjectRead]:
    if user.role == "student" and user.class_level and user.class_level != class_level:
        raise HTTPException(status_code=403, detail="You can only view subjects for your class.")
    rows = db.scalars(
        select(ClassSubject)
        .where(ClassSubject.class_level == class_level, ClassSubject.name.not_in(FUN_CATEGORIES))
        .order_by(ClassSubject.name)
    ).all()
    return [
        SubjectRead(
            id=subject.id,
            class_level=subject.class_level,
            name=subject.name,
            description=subject.description,
        )
        for subject in rows
    ]


@router.get("/fun-categories", response_model=list[SubjectRead])
def fun_categories(
    class_level: int = Query(ge=1, le=10),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[SubjectRead]:
    if user.role == "student" and user.class_level and user.class_level != class_level:
        raise HTTPException(status_code=403, detail="You can only view categories for your class.")
    rows = db.scalars(
        select(ClassSubject)
        .where(ClassSubject.class_level == class_level, ClassSubject.name.in_(FUN_CATEGORIES))
        .order_by(ClassSubject.name)
    ).all()
    return [
        SubjectRead(
            id=subject.id,
            class_level=subject.class_level,
            name=subject.name,
            description=subject.description,
        )
        for subject in rows
    ]


@router.post("/quiz/start", response_model=QuizStartResponse)
def start_quiz(payload: QuizStartRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> QuizStartResponse:
    subject = db.get(ClassSubject, payload.subject_id)
    if subject is None:
        raise HTTPException(status_code=404, detail="Subject not found.")
    if user.role == "student" and user.class_level and user.class_level != subject.class_level:
        raise HTTPException(status_code=403, detail="This subject is not available for your class.")

    category = subject.name if subject.name in FUN_CATEGORIES else None
    generation_subject = subject.description if category else subject.name
    questions = generate_quiz_questions(
        subject.class_level,
        generation_subject,
        payload.question_count,
        category=category,
    )
    if len(questions) != payload.question_count:
        raise HTTPException(status_code=502, detail="The quiz generator returned an unexpected number of questions.")
    for question in questions:
        options = question["options"]
        correct_index = question["correct_option_index"]
        if not isinstance(options, list) or len(options) != 4 or not isinstance(correct_index, int) or not 0 <= correct_index < 4:
            raise HTTPException(status_code=502, detail="The quiz generator returned invalid question data.")

    session = quiz_session_store.create(
        user_id=user.id,
        class_level=subject.class_level,
        subject_id=subject.id,
        subject_name=subject.name,
        questions=[{"index": index, **question} for index, question in enumerate(questions)],
    )
    return QuizStartResponse(
        session_id=session["session_id"],
        subject=subject.name,
        questions=[
            QuizQuestion(
                id=index,
                prompt=str(question["question_text"]),
                options=[str(option) for option in question["options"]],
                difficulty="medium",
                topic=str(question["topic"]),
            )
            for index, question in enumerate(questions)
        ],
    )


@router.post("/quiz/check-answer", response_model=QuizAnswerCheckResponse)
def check_quiz_answer(
    payload: QuizAnswerCheckRequest,
    user: User = Depends(get_current_user),
) -> QuizAnswerCheckResponse:
    is_correct, error = quiz_session_store.check_answer(
        str(payload.session_id),
        user.id,
        payload.question_id,
        payload.selected_option_index,
    )
    if error == "not_found":
        raise HTTPException(status_code=404, detail="Quiz session not found or expired.")
    if error == "invalid_question":
        raise HTTPException(status_code=422, detail="Question or answer choice is not part of this quiz.")
    if error == "already_checked":
        raise HTTPException(status_code=409, detail="This question has already been checked.")
    if is_correct is None:
        raise HTTPException(status_code=500, detail="Unable to check this answer.")
    return QuizAnswerCheckResponse(is_correct=is_correct)


@router.post("/quiz/submit", response_model=QuizResult)
def submit_quiz(payload: QuizSubmitRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> QuizResult:
    session_id = str(payload.session_id)
    session = quiz_session_store.claim(session_id, user.id)
    if session is None:
        completed = db.scalar(select(QuizAttempt).where(QuizAttempt.session_id == session_id, QuizAttempt.student_id == user.id))
        if completed is not None and completed.completed_at is not None:
            return QuizResult.model_validate(attempt_detail(completed).model_dump())
        raise HTTPException(status_code=404, detail="Quiz session not found or expired.")

    valid_indices = {str(question["index"]) for question in session["questions"]}
    if any(key not in valid_indices for key in payload.answers):
        quiz_session_store.restore(session)
        raise HTTPException(status_code=422, detail="Answers contain a question that is not part of this quiz.")

    snapshots = []
    selected_answers: dict[str, str] = {}
    score = 0
    for question in session["questions"]:
        index = question["index"]
        options = question["options"]
        selected_index = payload.answers.get(str(index))
        if selected_index is not None and (selected_index < 0 or selected_index >= len(options)):
            quiz_session_store.restore(session)
            raise HTTPException(status_code=422, detail=f"Answer choice for question {index + 1} is invalid.")
        selected_answer = options[selected_index] if selected_index is not None else None
        correct_answer = options[question["correct_option_index"]]
        is_correct = selected_index == question["correct_option_index"]
        score += int(is_correct)
        if selected_answer is not None:
            selected_answers[str(index)] = selected_answer
        snapshots.append(
            QuizQuestionSnapshot(
                index=index,
                question_text=question["question_text"],
                options=options,
                selected_answer=selected_answer,
                correct_answer=correct_answer,
                topic=question["topic"],
                explanation=question["explanation"],
                is_correct=is_correct,
            ).model_dump()
        )

    completed_at = datetime.now(timezone.utc)
    percentage = round(score / len(snapshots) * 100, 1)
    attempt = QuizAttempt(
        student_id=user.id,
        subject_id=session["subject_id"],
        session_id=session_id,
        question_ids=[],
        answers=selected_answers,
        snapshot=snapshots,
        score=score,
        total=len(snapshots),
        percentage=percentage,
        passed=percentage >= PASS_PERCENTAGE,
        started_at=session["created_at"],
        completed_at=completed_at,
    )
    db.add(attempt)
    try:
        db.commit()
        db.refresh(attempt)
    except SQLAlchemyError:
        db.rollback()
        quiz_session_store.restore(session)
        raise
    return QuizResult.model_validate(attempt_detail(attempt).model_dump())


@router.get("/quiz/history", response_model=list[AttemptRead])
def history(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[AttemptRead]:
    attempts = db.scalars(
        select(QuizAttempt).where(QuizAttempt.student_id == user.id, QuizAttempt.completed_at.is_not(None)).order_by(QuizAttempt.completed_at.desc())
    ).all()
    return [attempt_read(item) for item in attempts]


@router.get("/quiz/history/{attempt_id}", response_model=AttemptDetail)
def history_detail(attempt_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> AttemptDetail:
    attempt = db.get(QuizAttempt, attempt_id)
    if attempt is None or attempt.student_id != user.id or attempt.completed_at is None:
        raise HTTPException(status_code=404, detail="Quiz history entry not found.")
    return attempt_detail(attempt)
