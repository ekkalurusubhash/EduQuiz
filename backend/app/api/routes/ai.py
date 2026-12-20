from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.models import User
from app.schemas import GeneratedQuestionsRequest, GeneratedQuestionsResponse
from app.services.ai_generator import generate_questions

router = APIRouter(prefix="/api/ai", tags=["AI question generation"])


@router.post("/generate-questions", response_model=GeneratedQuestionsResponse)
def generate(payload: GeneratedQuestionsRequest, _: User = Depends(get_current_user)) -> GeneratedQuestionsResponse:
    return GeneratedQuestionsResponse(questions=generate_questions(payload.class_level, payload.subject, payload.count))
