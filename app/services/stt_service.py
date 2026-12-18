'''This is  speech-to-text + answer processing pipeline. It takes the candidate's recorded .webm audio,
sends it to Deepgram, gets the transcript, evaluates the answer, stores the answer/evaluation in PostgreSQL,
marks the question as answered, and returns the next interview question.'''


import datetime
import os
import uuid
# from deepgram import AsyncDeepgramClient
from  groq import AsyncGroq
from dotenv import load_dotenv
from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session
import tempfile
from app.models.interview import Interview
from app.models.interview_questions import InterviewQuestion
from app.models.answer import Answer
from app.models.evaluation import Evaluation
from app.services.conversation_service import ConversationService
from app.services.evaluation_service import evaluate_answer

load_dotenv()

# DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")
# conversation_service = ConversationService()

# deepgram = AsyncDeepgramClient(api_key=DEEPGRAM_API_KEY)  #creates a asynchronous deepgram client 

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

conversation_service = ConversationService()

groq_client = AsyncGroq(
    api_key=GROQ_API_KEY
)

async def transcribe_audio(
                            file_path: str,
                            language: str
                        ) -> str:

    try:

        with open(file_path, "rb") as audio:

            transcription = await groq_client.audio.transcriptions.create(
                file=audio,
                model="whisper-large-v3-turbo",
                language=language,
                response_format="text",
            )

        transcript = transcription.strip()

        return transcript

    except Exception as e:

        print(
            f"Groq STT Error | "
            f"language={language} | "
            f"{type(e).__name__}"
        )

        return ""



async def process_audio_upload(
    db: Session,
    meeting_token: str,
    interview_question_id: int,
    file: UploadFile
):
    

    #  Validate interview using the meeting_token
    interview = db.query(Interview).filter(
        Interview.meeting_token == meeting_token
    ).first()

    if not interview:
        raise HTTPException(status_code=404, detail="Invalid interview")

    #  Validate question using the interview_question_id and interview.id
    iq = db.query(InterviewQuestion).filter(
        InterviewQuestion.id == interview_question_id,
        InterviewQuestion.interview_id == interview.id
    ).first()

    if not iq:
        raise HTTPException(status_code=400, detail="Invalid interview_question_id")

    #  Enforce order of questions and prevent skipping if interview_question_id is not the first unanswered question
    prev_unanswered = db.query(InterviewQuestion).filter(
        InterviewQuestion.interview_id == interview.id,
        InterviewQuestion.order < iq.order,
        InterviewQuestion.is_answered == False
    ).first()

    if prev_unanswered:
        raise HTTPException(
            status_code=400,
            detail="Answer previous question first"
        )

    #  Prevent duplicate in case if already answered
    existing = db.query(Answer).filter(
        Answer.interview_question_id == interview_question_id
    ).first()

    if existing:
        raise HTTPException(status_code=400, detail="Already answered")

    #  Save file permanently (stored locally)
    UPLOAD_DIR = "uploads/answers"
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    filename = f"{uuid.uuid4()}.webm"
    path = os.path.join(UPLOAD_DIR, filename)

    with open(path, "wb") as f:
        while chunk := await file.read(1024 * 1024):
            f.write(chunk)

    transcript = await transcribe_audio(
                                        path,
                                        language=interview.language
                                    )

    if not transcript:
        # This is not a server failure — the recording was captured and
        # saved correctly, it just didn't contain usable speech (e.g. a
        # brief noise/cough followed by silence, or the candidate simply
        # not speaking during that attempt). No Answer row has been
        # created yet at this point, so nothing needs to be undone — the
        # frontend can safely retry the same interview_question_id.
        raise HTTPException(
            status_code=422,
            detail="We didn't catch a clear answer — please try again.",
        )

    #  Save answer FIRST (include audio path)
    answer_obj = Answer(
        interview_question_id=interview_question_id,
        transcript=transcript,
        audio_path=path
    )

    db.add(answer_obj)
    db.flush()   #  needed for answer_obj.id

    #  Evaluate AFTER answer exists
    score, feedback = await evaluate_answer(
        question=iq.question_text,
       answer=transcript
    )

    #  Create evaluation
    evaluation_obj = Evaluation(
        answer_id=answer_obj.id,
        overall_score=score,
        feedback=feedback
    )

    db.add(evaluation_obj)

    #  Mark answered
    iq.is_answered = True
    iq.asked_at = datetime.datetime.utcnow()

    #  Update interview status
    if interview.status == "scheduled":
        interview.status = "started"

    db.commit()

    #  Next question
    next_q = db.query(InterviewQuestion).filter(
        InterviewQuestion.interview_id == interview.id,
        InterviewQuestion.is_answered == False
    ).order_by(InterviewQuestion.order).first()

    if not next_q:

        closing_message = (
            conversation_service.closing_response(
                db=db,
                interview_id=interview.id
            )
        )

        interview.phase = "closed"

        db.commit()

        return {
            "next_question": None,
            "interview_completed": False,
            "closing_message": closing_message
        }
    return {
        "transcript": transcript,
        "next_question": {
            "id": next_q.id,
            "text": next_q.question_text
        }
    }


async def transcribe_upload(
    file: UploadFile,
    language: str
) -> str:

    audio_bytes = await file.read()

    with tempfile.NamedTemporaryFile(
        suffix=".webm",
        delete=False
    ) as tmp:

        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        return await transcribe_audio(
            tmp_path,
            language=language
        ) or ""

    finally:
        os.remove(tmp_path)