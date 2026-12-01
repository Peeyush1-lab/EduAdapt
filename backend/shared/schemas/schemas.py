from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- auth ----------
class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: str = "student"

    @field_validator("role")
    @classmethod
    def valid_role(cls, v):
        if v not in ("teacher", "student"):
            raise ValueError("role must be 'teacher' or 'student'")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(ORM):
    id: int
    full_name: str
    email: str
    role: str
    created_at: Optional[datetime] = None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- documents ----------
class TopicOut(ORM):
    id: int
    name: str
    keywords: str = ""


class ChunkOut(ORM):
    id: int
    chunk_index: int
    page_number: Optional[int] = None
    topic_id: Optional[int] = None
    text: str


class DocumentOut(ORM):
    id: int
    filename: str
    file_type: str
    size_bytes: int
    status: str
    error_message: Optional[str] = None
    created_at: datetime
    topics: List[TopicOut] = []


# ---------- questions ----------
class OptionIn(BaseModel):
    text: str = Field(min_length=1)
    is_correct: bool = False


class OptionOut(ORM):
    id: int
    position: int
    text: str
    is_correct: bool


class OptionPublic(ORM):
    """Option without the answer key (used while a student is attempting)."""
    id: int
    position: int
    text: str


class QuestionOut(ORM):
    id: int
    document_id: Optional[int] = None
    topic_id: Optional[int] = None
    topic_name: Optional[str] = None
    text: str
    explanation: str = ""
    difficulty: str
    status: str
    duplicate_of: Optional[int] = None
    similarity: Optional[float] = None
    options: List[OptionOut]


class QuestionPublic(ORM):
    id: int
    topic_name: Optional[str] = None
    text: str
    difficulty: str
    options: List[OptionPublic]


class GenerateRequest(BaseModel):
    document_id: int
    num_questions: int = Field(default=5, ge=1, le=30)
    difficulty: str = "medium"
    topic_id: Optional[int] = None

    @field_validator("difficulty")
    @classmethod
    def valid_difficulty(cls, v):
        if v not in ("easy", "medium", "hard"):
            raise ValueError("difficulty must be easy, medium or hard")
        return v


class QuestionUpdate(BaseModel):
    text: Optional[str] = None
    explanation: Optional[str] = None
    difficulty: Optional[str] = None
    options: Optional[List[OptionIn]] = None

    @field_validator("options")
    @classmethod
    def four_options(cls, v):
        if v is not None:
            if len(v) != 4:
                raise ValueError("exactly 4 options required")
            if sum(1 for o in v if o.is_correct) != 1:
                raise ValueError("exactly 1 correct option required")
        return v


# ---------- assessments ----------
class AssessmentCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = ""
    question_ids: List[int] = Field(min_length=1)
    duration_minutes: int = Field(default=30, ge=1, le=600)
    marks_per_question: float = Field(default=1.0, gt=0)
    available_from: Optional[datetime] = None
    available_until: Optional[datetime] = None


class AssignRequest(BaseModel):
    student_ids: List[int] = Field(min_length=1)


class AssessmentOut(ORM):
    id: int
    title: str
    description: str = ""
    duration_minutes: int
    marks_per_question: float
    available_from: Optional[datetime] = None
    available_until: Optional[datetime] = None
    question_count: int = 0
    status: Optional[str] = None  # for students: assigned | completed
    attempt_id: Optional[int] = None


class AssessmentDetail(AssessmentOut):
    questions: List[QuestionPublic] = []


class ResponseIn(BaseModel):
    question_id: int
    selected_option_id: Optional[int] = None


class SubmitRequest(BaseModel):
    responses: List[ResponseIn]


# ---------- results / learning ----------
class ResponseResult(BaseModel):
    question_id: int
    question_text: str
    topic_name: Optional[str] = None
    selected_option_id: Optional[int] = None
    correct_option_id: Optional[int] = None
    is_correct: bool
    explanation: str = ""


class TopicScore(BaseModel):
    topic_id: Optional[int] = None
    topic_name: str
    attempted: int
    correct: int
    accuracy: float


class ResultOut(BaseModel):
    attempt_id: int
    assessment_id: int
    assessment_title: str
    student_id: int
    score: float
    total_marks: float
    percentage: float
    submitted_at: Optional[datetime] = None
    topic_breakdown: List[TopicScore] = []
    responses: List[ResponseResult] = []


class RecommendationOut(ORM):
    id: int
    topic_id: Optional[int] = None
    topic_name: Optional[str] = None
    message: str
    priority: int
    recommended_difficulty: str
    created_at: datetime
