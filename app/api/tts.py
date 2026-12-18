from pydantic import BaseModel
from fastapi import APIRouter, HTTPException, Response, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.interview import Interview
from app.services.tts_service import generate_tts_bytes



router = APIRouter(prefix="/tts",
                    tags=["TTS(text to speech)"])


class TTSRequest(BaseModel):
    text: str
    meeting_token:str




import time


@router.post("/")
async def text_to_speech(
    payload: TTSRequest,
    db: Session = Depends(get_db)
):

    request_start = time.perf_counter()

    print("\n========== TTS REQUEST RECEIVED ==========")

    print(
        "TEXT LENGTH:",
        len(payload.text)
    )

    # Get interview
    interview = (
        db.query(Interview)
        .filter(
            Interview.meeting_token == payload.meeting_token
        )
        .first()
    )

    if not interview:
        raise HTTPException(
            status_code=404,
            detail="Interview not found"
        )

    language = interview.language

    print(
        "TTS LANGUAGE:",
        language
    )

    tts_start = time.perf_counter()

    audio_bytes = await generate_tts_bytes(
        payload.text,
        language=language
    )

    tts_elapsed = (
        time.perf_counter() - tts_start
    )

    print(
        "TTS GENERATION TIME:",
        f"{tts_elapsed:.2f}s"
    )

    print(
        "FINAL AUDIO SIZE:",
        len(audio_bytes) if audio_bytes else 0
    )

    if not audio_bytes:
        raise HTTPException(
            status_code=500,
            detail="TTS failed"
        )

    total_elapsed = (
        time.perf_counter() - request_start
    )

    print(
        "TOTAL TTS REQUEST TIME:",
        f"{total_elapsed:.2f}s"
    )

    return Response(
        content=audio_bytes,
        media_type="audio/wav"
    )