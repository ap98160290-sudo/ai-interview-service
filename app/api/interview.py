import asyncio

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile, File, BackgroundTasks
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.candidate_schema import CandidateCreate  #creates a Pydantic model for candidate data validation and serialization.
from app.services.cv_service import CVService
from app.schemas.interview_schema import ConfirmQuestionsRequest, ConversationRequest
from app.services.conversation_service import ConversationService
from app.services.question_generation_service import QuestionGenerationService
from app.services.interview_analyzer import InterviewAnalyzer
from app.services.interview_service import InterviewService
from app.services.stt_service import transcribe_upload
from app.core.config import settings
from app.models.interview import Interview
from app.services.jaas_service import generate_jaas_token
#This function ((generate_jaas_token))creates the JWT used to authenticate the candidate with Jitsi as a Service.
from app.services.stt_service import process_audio_upload




service = InterviewService()   #create an instance of the InterviewService class, which contains the business logic for managing interviews.
conversation_service = ConversationService()  #creare an instance of the ConversationService class, which handles the warm-up conversation flow with the candidate.
question_generation_service=QuestionGenerationService()

router = APIRouter(
    prefix="/interview",
    tags=["Interview"]
)     # it groups all the interview-related endpoints under the /interview path and tags them with "Interview" for documentation purposes.







#*******************************
# START INTERVIEW
#*******************************

@router.post("/start")
def start_interview(
    name: str = Form(...),
    email: str = Form(...),
    position: str = Form(...),
    language: str = Form("en"),
    cv: UploadFile | None = File(None),
    db: Session = Depends(get_db),
):
    candidate = CandidateCreate(
        name=name,
        email=email,
        position=position,
        language=language,
    )

    return service.start_interview(
        db=db,
        candidate_data=candidate,
        cv_file=cv,
    )






#******************************
# Generate Interview Questions
#******************************
@router.get("/{interview_id}/generate_interview_questions")
def generate_interview_questions(
    interview_id:int,
    db:Session=Depends(get_db)   #means run this dependency, get its result, and inject that result into my endpoint.
):
    """
    Generate interview questions for an existing interview.

    Questions are generated using:
    - Interview position
    - Interview language

    CV support will be added through the interview's
    optional candidate CV.

    IMPORTANT:
    Generated questions are NOT saved to the database here.
    They are returned to HR/Admin for review and confirmation.
    """


    # get interview:

    interview=(db.query(Interview).filter(Interview.id==interview_id).first())

    if not interview:

        raise HTTPException(status_code=404,
                            detail="Interview Not FOund")

    #validating interviewing

    if interview.status not in ["scheduled","started"]:
        return HTTPException(status_code=400,
                             detail="Questions Can't Be Generated For This Candidate/Interview")

    #generate questions:

    try:
        questions=(question_generation_service.generate_questions(
            position=interview.position,
            language=interview.language,
            cv_text=interview.cv_extracted_text
        )
        )

    except ValueError as exc:
        raise HTTPException(status_code=500,
        detail=str(exc))


    #return question for HR/Admin View

    return {
            "interview_id": interview.id,
            "position": interview.position,
            "language": interview.language,
            "cv_used": bool(
                interview.cv_extracted_text
            ),
            "questions": [
                {
                    "order": index,
                    "text": question
                }
                for index, question in enumerate(
                    questions,
                    start=1
                )
            ]
        }

#*******************************
# UPLOAD CV
#*******************************
@router.post("{interview_id}/upload-cv")
async def upload_candidate_cv(
    interview_id:int,
    file:UploadFile=File(...),
    db:Session=Depends(get_db),

):

    """
    Upload an optional candidate cv for interview
    
    The CV PDF Is:
    1. Validated
    2. Saved Locally
    3. Parsed Into Text
    4. Stored Against The Interview Record
    
    The Extractiontext will later be used for CV-based question generation."""

    # find interview:

    interview=db.query(Interview).filter(Interview.id==interview_id).first()

    if not interview:
        raise HTTPException(status_code=404,
                            detail="Interview Not Found")

    # Read Uplaoded File:
    try:
        file_bytes=await file.read()

    except Exception as exc:
        print("CV file read failed:", type(exc).__name__)


        raise HTTPException(status_code=400,
                            detail="Unable To Read Uplaoded CV Pdf")


    #process cv:
    try:
        file_path,extracted_text=(CVService.process_cv(file_bytes=file_bytes,
                                                       original_filename=file.filename,
                                                       content_type=file.content_type,))

    except ValueError as exc:
        raise HTTPException(status_code=400,
                            detail=str(exc))


    except Exception as exc:
        print("CV processing failed:", type(exc).__name__)


        raise HTTPException(status_code=500,
                            detail="Failed to Process CV")


    #store cv information to interview:
    try:
        interview.cv_pdf_path=file_path
        interview.cv_extracted_text=extracted_text
        db.commit()
        db.refresh(interview)

    except Exception as exc:
        db.rollback()

        print("Saving CV details failed:", type(exc).__name__)

        raise HTTPException(status_code=500,
                            detail="Failed TO Save CV Information")


    #return success
    return {
        "message":"CV Uplaoded Successfully",
        "interview_id":interview.id,
        "filename":file.filename,
        "cv_pdf_path":interview.cv_pdf_path,
        "extracted_text_length":len(interview.cv_extracted_text or ""),
    }
 



#******************************
# confirm questions
#******************************
@router.post("/{interview_id}/confirm-questions")
def confirm_questions(
    interview_id: int,
    payload: ConfirmQuestionsRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return service.confirm_questions(
        db=db,
        interview_id=interview_id,
        questions=payload.questions,
        background_tasks=background_tasks,
    )





# ******************************
# GET JAASTOKEN FOR CANDIDATE
# ******************************
@router.get("/{meeting_token}/jaas-token") 
def get_jaas_token(
    meeting_token: str,
    db: Session = Depends(get_db)
):
    """the frontend will call this endpoint to get the JWT for JaaS authentication. The JWT is generated based on the meeting token and candidate information."""
    interview = (
        db.query(Interview)
        .filter(
            Interview.meeting_token == meeting_token
        )
        .first()
    ) #purpose is to determine which interview the candidate is trying to access 

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    if interview.status not in [
        "scheduled",
        "started"
    ]:
        raise HTTPException(
            status_code=400,
            detail="Interview is not available"
        )

    candidate = interview.candidate  #as the interview is valid and available, we can retrieve the candidate associated with that interview. This candidate object contains the necessary information (name, email, and ID) to generate the JaaS token.

    #interview token is used  as the JaaS room name here.
    room_name = meeting_token

    token = generate_jaas_token(   #this function generates a JWT for JaaS authentication based on the meeting token and candidate information.
        room_name=room_name,
        user_id=str(candidate.id),
        name=candidate.name,
        email=candidate.email,
    )

    return {
        "jwt": token,
        "room_name": room_name,
        "app_id": settings.JAAS_APP_ID,
    }





# ****************************
# GET INTERVIEW DETAILS     
# ****************************
@router.get("/{meeting_token}")
def get_interview_details(
    meeting_token: str,
    db: Session = Depends(get_db)
):
    return service.get_interview_details(db, meeting_token)




# ***************************
# UPLOAD AUDIO (CORE FLOW)
# ***************************
@router.post("/upload-audio")
async def upload_audio(
    meeting_token: str,
    interview_question_id: int,
    file: UploadFile = File(...),  #tells FastAPI that file comes from a multipart file upload.
    db: Session = Depends(get_db)
):
    return await process_audio_upload(
        db=db,
        meeting_token=meeting_token,
        interview_question_id=interview_question_id,
        file=file
    )



# ******************************
# WARM-UP CONVERSATION         
# ******************************
@router.post("/{meeting_token}/conversation")
def interview_conversation(
    meeting_token: str,
    payload: ConversationRequest,
    db: Session = Depends(get_db)
):
    interview = (
        db.query(Interview)
        .filter(
            Interview.meeting_token == meeting_token
        )
        .first()
    )

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    if interview.status not in ["scheduled", "started"]:
        raise HTTPException(
            status_code=400,
            detail="Interview is not available"
        )

    if interview.phase != "warmup":
        raise HTTPException(
            status_code=400,
            detail="Interview is not in warm-up phase"
        )

    
    # Interview session has now actually started
    
    if interview.status == "scheduled":
        interview.status = "started"
        interview.started_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(interview)

    
    # Generate AI warm-up response
    
    result = conversation_service.generate_warmup_response(
        db=db,
        interview_id=interview.id,
        candidate_message=payload.message
    )

    return result


# ******************************
# WARM-UP AUDIO TRANSCRIPTION  
# ******************************
@router.post("/warmup-transcribe")
async def warmup_transcribe(meeting_token: str,
                            file: UploadFile = File(...),
                            db: Session = Depends(get_db)):
    interview = db.query(Interview).filter(Interview.meeting_token == meeting_token).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    return {"transcript": await transcribe_upload(file, language=interview.language)}


#******************************
# COMPLETE INTERVIEW
#******************************
@router.post("/{meeting_token}/complete")
async def complete_interview(
    meeting_token: str,
    db: Session = Depends(get_db)
):
    """Mark interview complete and automatically generate analysis."""

    interview = (
        db.query(Interview)
        .filter(
            Interview.meeting_token == meeting_token
        )
        .first()
    )

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    if interview.status == "completed":
        return {
            "detail": "Interview already completed"
        }

    # Mark interview as completed
    interview.status = "completed"
    interview.ended_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(interview)

    # Automatically generate overall interview analysis
    try:

        analysis = await InterviewAnalyzer.analyze(
            db=db,
            interview_id=interview.id
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    return {
        "detail": "Interview finalized and analyzed",
        "status": interview.status,
        "interview_id": interview.id,
        "analysis": {
            "overall_score": analysis.overall_score,
            "technical_score": analysis.technical_score,
            "communication_score": analysis.communication_score,
            "strengths": analysis.strengths,
            "weaknesses": analysis.weaknesses,
            "summary": analysis.summary
        }
    }

# endpoint for interview analysis (not used in the main project but useful for testing )

@router.post("/{interview_id}/analyze")
async def analyze_interview(
    interview_id: int,
    db: Session = Depends(get_db)
):

    interview = (
        db.query(Interview)
        .filter(
            Interview.id == interview_id
        )
        .first()
    )

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    if interview.status != "completed":
        raise HTTPException(
            status_code=400,
            detail="Interview is not completed"
        )

    try:

        analysis = await InterviewAnalyzer.analyze(
            db=db,
            interview_id=interview_id
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    return {
        "interview_id": interview_id,

        "analysis": {

            "overall_score":
                analysis.overall_score,

            "technical_score":
                analysis.technical_score,

            "communication_score":
                analysis.communication_score,

            "strengths":
                analysis.strengths,

            "weaknesses":
                analysis.weaknesses,

            "summary":
                analysis.summary
        }
    }