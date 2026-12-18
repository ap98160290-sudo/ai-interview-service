from sqlalchemy import (
    Column,
    Integer,
    ForeignKey,
    Boolean,
    DateTime,
    Text
)

from sqlalchemy.orm import relationship

from app.core.database import Base


class InterviewQuestion(Base):

    __tablename__ = "interview_question"

    id = Column(Integer,primary_key=True,index=True)

    interview_id = Column(Integer,ForeignKey("interview.id"),  nullable=False )

     
    question_text = Column(
                            Text,
                            nullable=True
                        )

    order = Column(
                    Integer,
                    nullable=False
                )

    is_answered = Column(
                        Boolean,
                        default=False
                    )

    asked_at = Column(
                        DateTime,
                        nullable=True
                    )

    interview = relationship(
        "Interview",
        back_populates="interview_questions"
    )

    

    answer = relationship(
        "Answer",
        back_populates="interview_question",
        uselist=False,
        cascade="all, delete-orphan"
    )