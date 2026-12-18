import uuid

from sqlalchemy import Column, Integer, String, ForeignKey, DateTime , Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class Interview(Base):
    __tablename__ = "interview"

    id = Column(Integer, primary_key=True, index=True)

    candidate_id = Column(
        Integer,
        ForeignKey("candidate.id"),
        nullable=False
    )

    # scheduled | started | completed | cancelled
    status = Column(
        String(50),
        nullable=False,
        default="scheduled"
    )
    position = Column(
        String(100),
        nullable=False
    )
    
    language=Column(String(10),
                    nullable=False,
                    default='en')  #en (english) , hi (hindi) , ar(arabic)


    cv_pdf_path = Column(
    String(500),
    nullable=True
)

    cv_extracted_text = Column(
        Text,
        nullable=True
    )

    meeting_token = Column(
        String(36),
        unique=True,
        nullable=False,
        default=lambda: str(uuid.uuid4())
    )

    # When HR scheduled the interview
    scheduled_at = Column(DateTime, nullable=False)

    # When candidate actually joins
    started_at = Column(DateTime)

    # When interview finishes
    ended_at = Column(DateTime)

    phase = Column(
    String,
    default="warmup",
    nullable=False
)

    candidate = relationship(
        "Candidate",
        back_populates="interviews"
    )

    interview_questions = relationship(
        "InterviewQuestion",
        back_populates="interview",
        cascade="all, delete-orphan"
    )

    analysis=relationship(
        "InterviewAnalysis",
        back_populates='interview',
        uselist=False,
        cascade='all , delete-orphan'
    )