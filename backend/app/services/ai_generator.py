import json

from fastapi import HTTPException
from google.genai.errors import APIError
from pydantic import ValidationError

from app.core.config import settings
from app.schemas import GeneratedQuestion, QuizGeneratedQuestion


def generate_questions(class_level: int, subject: str, count: int) -> list[GeneratedQuestion]:
    if not settings.gemini_api_key:
        raise HTTPException(status_code=503, detail="AI generation is not configured. Set GEMINI_API_KEY in backend/.env.")

    from google import genai

    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = (
        f"Create exactly {count} original multiple-choice quiz questions for Class {class_level} "
        f"on {subject}. Return only a JSON array with objects containing prompt, options "
        f"(4 strings), correct_answer (exactly one option), explanation, and difficulty "
        f"(easy, medium, or hard). Keep language age-appropriate."
    )
    try:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )
        payload = json.loads(response.text or "")
        if not isinstance(payload, list) or len(payload) != count:
            raise ValueError("The model returned an unexpected number of questions.")
        return [GeneratedQuestion.model_validate(item) for item in payload]
    except (ValueError, TypeError, json.JSONDecodeError, ValidationError) as exc:
        raise HTTPException(status_code=502, detail="The AI provider returned invalid quiz data. Please try again.") from exc
    except APIError as exc:
        raise HTTPException(status_code=502, detail="The AI question provider is temporarily unavailable.") from exc


def generate_quiz_questions(
    class_level: int,
    subject: str,
    count: int,
    fallback_questions: list[dict[str, object]],
) -> list[dict[str, object]]:
    if not settings.gemini_api_key:
        if len(fallback_questions) < count:
            raise HTTPException(
                status_code=409,
                detail=f"This subject has {len(fallback_questions)} questions. Add at least {count} questions or configure AI generation.",
            )
        return fallback_questions[:count]

    from google import genai

    prompt = (
        f"Create exactly {count} original, accurate, age-appropriate multiple-choice questions "
        f"for CBSE/NCERT Class {class_level} {subject}, aligned to the expected curriculum "
        "and suitable for formative practice. Each item must have four distinct options and "
        "one correct option. Return only a JSON array with objects containing question_text, "
        "options (exactly four strings), correct_option_index (0-3), explanation, and topic."
    )
    try:
        client = genai.Client(api_key=settings.gemini_api_key)
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )
        payload = json.loads(response.text or "")
        if not isinstance(payload, list) or len(payload) != count:
            raise ValueError("The model returned an unexpected number of questions.")
        return [item.model_dump() for item in (QuizGeneratedQuestion.model_validate(value) for value in payload)]
    except (ValueError, TypeError, json.JSONDecodeError, ValidationError) as exc:
        raise HTTPException(status_code=502, detail="The AI provider returned invalid quiz data. Please try again.") from exc
    except APIError as exc:
        raise HTTPException(status_code=502, detail="The AI question provider is temporarily unavailable.") from exc
