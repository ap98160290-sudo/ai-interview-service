from pydantic import BaseModel , Field , ConfigDict

class InterviewAnalysisResult(BaseModel):


    model_config=ConfigDict(extra="forbid")

    overall_score: int=Field(gt=0, lt=10 ,description="Overall Interview Score")

    technical_score: int = Field( ge=0, le=10 , description= "Technical Score "
    )

    communication_score: int = Field( ge=0,le=10 , description="how good the candidate is in communication"
    )

    strengths: list[str]=Field( description="The Candidates Main Strengths")

    weaknesses:list[str]=Field(description="The  candidate's main weakness")

    summary : str =Field(description="Obverall assessment of the candidate")

    recommendation:str =Field(description="Overall Recommendation")