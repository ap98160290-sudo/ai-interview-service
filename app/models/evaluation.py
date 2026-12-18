from sqlalchemy import Column, Integer, ForeignKey, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class Evaluation(Base):
    __tablename__ = "evaluation"

    id = Column(Integer, primary_key=True, index=True)

    answer_id = Column(
        Integer,
        ForeignKey("answer.id"),
        nullable=False
    )

    technical = Column(Integer)
    communication = Column(Integer)
    confidence = Column(Integer)
    # grammar = Column(Integer)
    overall_score = Column(Integer)



    feedback = Column(Text)

    answer = relationship(
        "Answer",
        back_populates="evaluation"
    )