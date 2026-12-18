from sqlalchemy import Column, Integer, ForeignKey, String, Text, DateTime
from sqlalchemy.orm import relationship
from app.core.database import Base


class Answer(Base):
    __tablename__ = "answer"

    id = Column(Integer, primary_key=True, index=True)

    interview_question_id = Column(
        Integer,
        ForeignKey("interview_question.id"),
        nullable=False,
        unique=True
    )

    audio_path = Column(String(500))

    transcript = Column(Text)

    # duration = Column(Integer)

    created_at = Column(DateTime)

    interview_question = relationship(
        "InterviewQuestion",
        back_populates="answer"
    )

    evaluation = relationship(
        "Evaluation",
        back_populates="answer",
        uselist=False
    )