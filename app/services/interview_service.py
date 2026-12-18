import uuid
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from app.services.cv_service import CVService
from app.services.question_generation_service import (
    QuestionGenerationService
)
from fastapi import BackgroundTasks, HTTPException, UploadFile

from app.core.config import settings

from app.models.candidate import Candidate
from app.models.interview import Interview
from app.models.interview_questions import InterviewQuestion
from app.services.email_service import send_interview_invitation
from app.schemas.candidate_schema import CandidateCreate
from app.schemas.interview_schema import InterviewDetailsResponse


class InterviewService:


    question_generation_service = QuestionGenerationService()

    #  START INTERVIEW
    def start_interview(
    self,
    db: Session,
    candidate_data: CandidateCreate,
    cv_file:UploadFile | None = None,
    
):
        """
        Create an interview and generate questions for HR/Admin review.

        Flow:
        1. Get/Create candidate
        2. Check active interview
        3. Create interview
        4. If CV is uploaded:
        - Save CV locally
        - Extract CV text
        - Store CV path and extracted text in Interview
        - Generate questions using position + language + CV
        5. If CV is not uploaded:
        - Generate questions using position + language
        6. Commit interview
        7. Return generated questions for HR review

        Questions are NOT saved to InterviewQuestion yet.
        They will be saved only after HR/Admin confirms them.
        """

        try:

            # 1. GET OR CREATE CANDIDATE
            

            candidate = self.get_candidate_by_email(
                db,
                candidate_data.email
            )

            if not candidate:
                candidate = self.create_candidate(
                    db,
                    candidate_data
                )

            # 2. CHECK ACTIVE INTERVIEW

            active = self.has_active_interview(
                db,
                candidate
            )

            if active:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "An interview is already scheduled "
                        "for this candidate. "
                        "Please check your email for the link."
                    ),
                )

            # 3. CREATE INTERVIEW

            meeting_token = self.generate_meeting_token()

            position = candidate_data.position
            language = candidate_data.language

            interview = self.create_interview(
                db=db,
                candidate=candidate,
                meeting_token=meeting_token,
                position=position,
                language=language,
            )

            # 4. GENERATE QUESTIONS on the basis of two scenarios:
            cv_extracted_text=None
            if  cv_file:

                # read uploaded pdf into memory
                file_bytes=cv_file.file.read()

                try:

                    cv_pdf_path,cv_extracted_text=CVService.process_cv(
                        file_bytes=file_bytes,
                        original_filename=cv_file.filename,
                        content_type=cv_file.content_type,
                    )

                except ValueError as exc:
                    raise HTTPException(status_code=400,
                                        detail=str(exc))

                # store cv information in interview:
                interview.cv_pdf_path=cv_pdf_path
                interview.cv_extracted_text=cv_extracted_text


            #GENERATE QUESTIONS :

            questions=(
                self.question_generation_service.generate_questions(
                    position=position,
                    language=language,
                    cv_text=cv_extracted_text,
                    number_of_questions=10,
                )
            )
                

            

            # 5. COMMIT INTERVIEW

            db.commit()

            db.refresh(interview)

            # 6. RETURN QUESTIONS FOR HR REVIEW

            return {
                "interview_id": interview.id,
                "meeting_token": interview.meeting_token,
                "position": interview.position,
                "language": interview.language,
                "questions": questions,
                "message": (
                    "Interview created and questions generated. "
                    "Please review the questions before confirming "
                    "the interview."
                )
            }

        except Exception:
            db.rollback()
            raise


        
    #  GET INTERVIEW DETAILS
    def get_interview_details(
        self,
        db: Session,
        meeting_token: str
    ) -> InterviewDetailsResponse:
        """
        Validates token and returns current question

        The service presumably retrieves things such as:
        1) candidate information
        2) interview status
        3) phase
        4) current/assigned questions
        5) meeting information

        """

        interview = db.query(Interview).filter(
            Interview.meeting_token == meeting_token
        ).first()

        if not interview:
            raise HTTPException(status_code=404,
                                 detail="Interview not found")

        if interview.status not in ["scheduled", "started"]:

            raise HTTPException(status_code=400,
                                 detail="Interview not available")

        # Get current unanswered question
        iq = db.query(InterviewQuestion).filter(
            InterviewQuestion.interview_id == interview.id,
            InterviewQuestion.is_answered == False
        ).order_by(InterviewQuestion.order).first()

        return InterviewDetailsResponse(
            candidate_name=interview.candidate.name,
            status=interview.status,
            phase=interview.phase,
            question={
                "id": iq.id,
                "text": iq.question_text
            } if iq else None,
            language=interview.language   #the frontend can know the language associated with the interview
            #(backend remains the single source of truth for the language. {meeting_token --> interview --> interview_language})
        )



    #GET CANDIDATE

    def get_candidate_by_email(
        self,
        db: Session,
        email: str
    ) -> Candidate | None:
        return db.query(Candidate).filter(
            Candidate.email == email
        ).first()

    #  CREATE CANDIDATE
    
    def create_candidate(
        self,
        db: Session,
        candidate_data: CandidateCreate
    ) -> Candidate:

        candidate = Candidate(
            name=candidate_data.name,
            email=candidate_data.email
        )

        try:
            db.add(candidate)
            db.flush()
            db.refresh(candidate)
            return candidate

        except SQLAlchemyError:
            db.rollback()
            raise

    #  CHECK ACTIVE INTERVIEW
    def has_active_interview(
        self,
        db: Session,
        candidate: Candidate
    ) -> Interview | None:

        return db.query(Interview).filter(
            Interview.candidate_id == candidate.id,
            Interview.status.in_(["scheduled", "started"])
        ).first()

    #  CREATE INTERVIEW
    def create_interview( self,
                          db: Session,
                          candidate: Candidate,
                          meeting_token: str,
                          position: str,
                          language: str ) -> Interview:

        interview = Interview(
                            candidate_id=candidate.id,
                            meeting_token=meeting_token,
                            status="scheduled",
                            scheduled_at=datetime.utcnow(),
                            position=position,
                            language=language
                        )

        try:
            db.add(interview)
            db.flush()
            db.refresh(interview)
            return interview

        except SQLAlchemyError:
            db.rollback()
            raise

    #  GENERATE TOKEN
    def generate_meeting_token(self) -> str:
        return str(uuid.uuid4())


    def generate_candidate_link(
    self,
    meeting_token: str
) -> str:

        return (
            f"{settings.FRONTEND_URL}"
            f"?token={meeting_token}"
        )



    def confirm_questions(
    self,
    db: Session,
    interview_id: int,
    questions: list,
    background_tasks: BackgroundTasks,
):
        """
        Save HR-confirmed interview questions and send
        the interview invitation email.
        """

        interview = db.query(Interview).filter(
            Interview.id == interview_id
        ).first()

        if not interview:
            raise HTTPException(
                status_code=404,
                detail="Interview not found"
            )

        if not questions:
            raise HTTPException(
                status_code=400,
                detail="At least one question is required"
            )

        try:

            
            # Remove any previously confirmed questions
            # for this interview.
            

            db.query(InterviewQuestion).filter(
                InterviewQuestion.interview_id == interview.id
            ).delete(
                synchronize_session=False
            )

            
            # Save confirmed questions
            

            for index, question in enumerate(
                questions
            ):

                question_text = question.text.strip()

                if not question_text:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Question {index + 1} cannot be empty"
                    )

                interview_question = InterviewQuestion(
                    interview_id=interview.id,
                    question_text=question_text,
                    order=index,
                    is_answered=False,
                )

                db.add(interview_question)

            db.commit()

            
            # Refresh interview
            

            db.refresh(interview)

        except Exception:

            db.rollback()
            raise

        # Generate candidate interview link

        meeting_link = self.generate_candidate_link(
            interview.meeting_token
        )

        # Send invitation email

        background_tasks.add_task(
            send_interview_invitation,
            candidate_name=interview.candidate.name,
            candidate_email=interview.candidate.email,
            meeting_link=meeting_link,
            position=interview.position,
            language=interview.language,
        )

        return {
            "message": (
                "Questions confirmed successfully. "
                "Interview invitation has been sent."
            ),
            "interview_id": interview.id,
            "question_count": len(questions),
        }