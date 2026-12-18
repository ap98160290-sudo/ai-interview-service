from pydantic import BaseModel, ConfigDict
from typing import Optional


class InterviewQuestionOut(BaseModel):
    text: str
    id : int


class InterviewDetailsResponse(BaseModel):
    candidate_name: str
    status: str
    phase: str
    question: Optional[InterviewQuestionOut] = None
    language: str

    model_config = ConfigDict(from_attributes=True)


class ConversationRequest(BaseModel):
    message: str | None = None


class ConfirmedQuestion(BaseModel):
    text: str


class ConfirmQuestionsRequest(BaseModel):
    questions: list[ConfirmedQuestion]


