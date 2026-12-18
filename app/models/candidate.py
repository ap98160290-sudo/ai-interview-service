from sqlalchemy import Column , Integer , String
from sqlalchemy.orm import relationship

from app.core.database import Base

class Candidate(Base):

    __tablename__="candidate"

    id=Column(Integer , primary_key=True , index=True)
    name=Column(String(256) ,  nullable=False)
    email=Column(String(256) , unique=True , nullable=False)

    
    interviews = relationship(
    "Interview",
    back_populates="candidate"
)