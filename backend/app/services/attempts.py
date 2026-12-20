from datetime import datetime, timezone

from app.models import QuizAttempt
from app.schemas import AttemptDetail, AttemptRead, QuizQuestionSnapshot

PASS_PERCENTAGE = 50


def attempt_detail(attempt: QuizAttempt, *, include_student: bool = False) -> AttemptDetail:
    snapshot = attempt.snapshot or []
    questions = [QuizQuestionSnapshot.model_validate(question) for question in snapshot]
    if not questions and attempt.question_ids:
        by_id = {question.id: question for question in attempt.subject.questions}
        for index, question_id in enumerate(attempt.question_ids):
            question = by_id.get(question_id)
            if question is None:
                continue
            selected = attempt.answers.get(str(question_id))
            questions.append(
                QuizQuestionSnapshot(
                    index=index,
                    question_text=question.prompt,
                    options=question.options,
                    selected_answer=selected,
                    correct_answer=question.correct_answer,
                    topic=attempt.subject.name,
                    explanation=question.explanation,
                    is_correct=selected is not None and selected.casefold() == question.correct_answer.casefold(),
                )
            )

    score = attempt.score or 0
    percentage = attempt.percentage
    if percentage is None:
        percentage = round(score / attempt.total * 100, 1) if attempt.total else 0
    return AttemptDetail(
        id=attempt.id,
        subject=attempt.subject.name,
        class_level=attempt.subject.class_level,
        score=score,
        total=attempt.total,
        percentage=percentage,
        passed=attempt.passed if attempt.passed is not None else percentage >= PASS_PERCENTAGE,
        completed_at=attempt.completed_at or datetime.now(timezone.utc),
        questions=questions,
        student_name=attempt.user.name if include_student else None,
    )


def attempt_read(attempt: QuizAttempt) -> AttemptRead:
    score = attempt.score or 0
    percentage = attempt.percentage
    if percentage is None:
        percentage = round(score / attempt.total * 100, 1) if attempt.total else 0
    return AttemptRead(
        id=attempt.id,
        subject=attempt.subject.name,
        class_level=attempt.subject.class_level,
        score=score,
        total=attempt.total,
        percentage=percentage,
        passed=attempt.passed if attempt.passed is not None else percentage >= PASS_PERCENTAGE,
        completed_at=attempt.completed_at or datetime.now(timezone.utc),
    )
