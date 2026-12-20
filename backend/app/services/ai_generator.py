import logging
import secrets

from fastapi import HTTPException
from google.genai.errors import APIError
from google.genai._gaos.lib.compat_errors import GeminiNextGenAPIClientError
from httpx import HTTPError
from pydantic import BaseModel, Field, ValidationError, model_validator

from app.core.config import settings
from app.schemas import GeneratedQuestion as PreviewQuestion

logger = logging.getLogger(__name__)

AI_UNAVAILABLE_DETAIL = (
    "AI quiz generation is currently unavailable. Please check GEMINI_API_KEY or try again."
)


class GeneratedQuestion(BaseModel):
    question_text: str = Field(min_length=5, max_length=2000)
    options: list[str] = Field(min_length=4, max_length=4)
    correct_option_index: int = Field(ge=0, le=3)
    explanation: str = Field(min_length=1, max_length=2000)
    topic: str = Field(min_length=1, max_length=120)

    @model_validator(mode="after")
    def options_are_distinct(self) -> "GeneratedQuestion":
        if any(not option.strip() for option in self.options):
            raise ValueError("Answer options cannot be empty.")
        if len({option.strip().casefold() for option in self.options}) != 4:
            raise ValueError("Quiz answer options must be distinct.")
        return self


class QuizBatch(BaseModel):
    questions: list[GeneratedQuestion] = Field(min_length=1)


def _generate_batch(
    class_level: int,
    subject: str,
    count: int,
    *,
    category: str | None = None,
) -> list[GeneratedQuestion]:
    if not settings.gemini_api_key:
        raise HTTPException(status_code=503, detail=AI_UNAVAILABLE_DETAIL)

    from google import genai
    from google.genai import types

    if category:
        learning_context = (
            f"Kids Fun Learning category '{category}' for a Class {class_level} student. "
            f"Category guidance: {subject}."
        )
    else:
        learning_context = f"CBSE/NCERT Class {class_level} subject {subject}."

    curriculum_instruction = (
        "Keep questions focused on this fun-learning category and do not add unrelated school topics. "
        if category
        else "Align school subject questions with the expected CBSE/NCERT curriculum. "
    )
    prompt = (
        f"Create exactly {count} fresh, varied, age-appropriate multiple-choice questions for "
        f"{learning_context} {curriculum_instruction}"
        "Each question must have exactly four distinct, non-empty options, one correct option index "
        "from 0 to 3, a short student-friendly explanation, and a concise topic. Do not reuse a "
        "fixed set or repeat questions within this batch. Return only data matching the supplied "
        "JSON schema. This request's variation token is "
        f"{secrets.token_hex(8)}."
    )
    client = genai.Client(
        api_key=settings.gemini_api_key,
        http_options=types.HttpOptions(timeout=60_000),
    )
    try:
        interaction = client.interactions.create(
            model=settings.gemini_model,
            input=prompt,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": QuizBatch.model_json_schema(),
            },
            store=False,
        )
        if not interaction.output_text:
            raise ValueError("The AI provider returned no quiz data.")
        batch = QuizBatch.model_validate_json(interaction.output_text)
        if len(batch.questions) != count:
            raise ValueError("The AI provider returned an unexpected number of questions.")
        return batch.questions
    except (HTTPError, APIError, GeminiNextGenAPIClientError) as exc:
        status_code = getattr(exc, "status_code", None)
        logger.warning(
            "Gemini Interactions request failed: error_type=%s status_code=%s",
            type(exc).__name__,
            status_code,
        )
        if status_code == 404:
            detail = "The configured Gemini model is unavailable. Set GEMINI_MODEL to an enabled model."
        elif status_code in (401, 403):
            detail = "Gemini rejected the API key or it lacks access. Check GEMINI_API_KEY permissions."
        else:
            detail = AI_UNAVAILABLE_DETAIL
        raise HTTPException(status_code=503, detail=detail) from exc
    except (ValueError, TypeError, ValidationError) as exc:
        raise HTTPException(
            status_code=502,
            detail="The AI provider returned invalid quiz data. Please try again.",
        ) from exc
    finally:
        client.close()


def generate_quiz_questions(
    class_level: int,
    subject: str,
    count: int,
    *,
    category: str | None = None,
) -> list[dict[str, object]]:
    if count < 10:
        raise HTTPException(status_code=422, detail="A quiz must contain at least 10 questions.")
    return [question.model_dump() for question in _generate_batch(class_level, subject, count, category=category)]


def generate_questions(class_level: int, subject: str, count: int) -> list[PreviewQuestion]:
    questions = _generate_batch(class_level, subject, count)
    return [
        PreviewQuestion(
            prompt=question.question_text,
            options=question.options,
            correct_answer=question.options[question.correct_option_index],
            explanation=question.explanation,
            difficulty="medium",
        )
        for question in questions
    ]
