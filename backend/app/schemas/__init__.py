from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    class_level: int = Field(ge=1, le=10)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class UserRead(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    class_level: int | None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


class SubjectRead(BaseModel):
    id: int
    class_level: int
    name: str
    description: str
    question_count: int = 0


class SubjectCreate(BaseModel):
    class_level: int = Field(ge=1, le=10)
    name: str = Field(min_length=2, max_length=100)
    description: str = Field(default="", max_length=300)


class SubjectUpdate(BaseModel):
    class_level: int | None = Field(default=None, ge=1, le=10)
    name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=300)


class QuestionRead(BaseModel):
    id: int
    subject_id: int
    prompt: str
    options: list[str]
    correct_answer: str | None = None
    explanation: str = ""
    difficulty: str = "medium"

    model_config = ConfigDict(from_attributes=True)


class QuestionCreate(BaseModel):
    subject_id: int
    prompt: str = Field(min_length=5, max_length=2000)
    options: list[str] = Field(min_length=4, max_length=4)
    correct_answer: str = Field(min_length=1, max_length=500)
    explanation: str = Field(default="", max_length=2000)
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")

    @model_validator(mode="after")
    def options_are_distinct(self) -> "QuestionCreate":
        if len({option.strip().casefold() for option in self.options}) != 4:
            raise ValueError("Question options must be distinct.")
        return self


class QuestionUpdate(BaseModel):
    subject_id: int | None = None
    prompt: str | None = Field(default=None, min_length=5, max_length=2000)
    options: list[str] | None = Field(default=None, min_length=4, max_length=4)
    correct_answer: str | None = Field(default=None, min_length=1, max_length=500)
    explanation: str | None = Field(default=None, max_length=2000)
    difficulty: str | None = Field(default=None, pattern="^(easy|medium|hard)$")

    @model_validator(mode="after")
    def options_are_distinct(self) -> "QuestionUpdate":
        if self.options is not None and len({option.strip().casefold() for option in self.options}) != 4:
            raise ValueError("Question options must be distinct.")
        return self


class QuizStartRequest(BaseModel):
    subject_id: int
    question_count: int = Field(default=10, ge=10, le=30)


class QuizQuestion(BaseModel):
    id: int
    prompt: str
    options: list[str]
    difficulty: str
    topic: str


class QuizStartResponse(BaseModel):
    session_id: str
    subject: str
    questions: list[QuizQuestion]


class QuizAnswerCheckRequest(BaseModel):
    session_id: UUID
    question_id: int = Field(ge=0)
    selected_option_index: int = Field(ge=0, le=3)


class QuizAnswerCheckResponse(BaseModel):
    is_correct: bool


class QuizSubmitRequest(BaseModel):
    session_id: UUID
    answers: dict[str, int]


class QuizQuestionSnapshot(BaseModel):
    index: int
    question_text: str
    options: list[str] = Field(min_length=4, max_length=4)
    selected_answer: str | None
    correct_answer: str
    topic: str
    explanation: str
    is_correct: bool


class AttemptDetail(BaseModel):
    id: int
    subject: str
    class_level: int
    score: int
    total: int
    percentage: float
    passed: bool
    completed_at: datetime
    questions: list[QuizQuestionSnapshot]
    student_name: str | None = None


class QuizResult(AttemptDetail):
    pass


class AttemptRead(BaseModel):
    id: int
    subject: str
    class_level: int
    score: int
    total: int
    percentage: float
    passed: bool
    completed_at: datetime


class GeneratedQuestionsRequest(BaseModel):
    class_level: int = Field(ge=1, le=10)
    subject: str = Field(min_length=2, max_length=100)
    count: int = Field(default=5, ge=1, le=20)


class GeneratedQuestion(BaseModel):
    prompt: str
    options: list[str] = Field(min_length=2, max_length=6)
    correct_answer: str
    explanation: str = ""
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")

    @model_validator(mode="after")
    def correct_answer_is_an_option(self) -> "GeneratedQuestion":
        if self.correct_answer not in self.options:
            raise ValueError("The correct answer must match one of the options.")
        return self


class QuizGeneratedQuestion(BaseModel):
    question_text: str = Field(min_length=5, max_length=2000)
    options: list[str] = Field(min_length=4, max_length=4)
    correct_option_index: int = Field(ge=0, le=3)
    explanation: str = Field(default="", max_length=2000)
    topic: str = Field(min_length=1, max_length=120)

    @model_validator(mode="after")
    def options_are_distinct(self) -> "QuizGeneratedQuestion":
        if len({option.strip().casefold() for option in self.options}) != 4:
            raise ValueError("Quiz answer options must be distinct.")
        return self


class GeneratedQuestionsResponse(BaseModel):
    questions: list[GeneratedQuestion]
    preview_only: bool = True


class DashboardStats(BaseModel):
    student_count: int
    subject_count: int
    question_count: int
    attempt_count: int


class StudentSummary(UserRead):
    attempt_count: int = 0
