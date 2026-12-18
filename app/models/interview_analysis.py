from sqlalchemy import Column, Integer, String, ForeignKey, DateTime , Boolean , JSON , Text
from sqlalchemy.orm import relationship
from app.core.database import Base
import datetime

class InterviewAnalysis(Base):
    __tablename__= "interview_analysis"

    id=Column(Integer , primary_key=True , index=True)
    interview_id=Column(Integer , ForeignKey("interview.id"), nullable=False , unique=True)

    overall_score=Column(Integer , nullable=False)

    technical_score=Column(Integer)
    communication_score=Column(Integer)
    strengths=Column(JSON)
    weaknesses=Column(JSON)
    summary=Column(Text)

    recommendation=Column(Text)

    created_at=Column(DateTime, default=datetime.datetime.utcnow)

    email_sent=Column(Boolean, default=False)

    interview=relationship(
        "Interview",
        back_populates='analysis'
    )

