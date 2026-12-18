import os
import re
from app.models.interview import Interview
from groq import Groq
from sqlalchemy.orm import Session

from app.models.interview_messages import InterviewMessage
from dotenv import load_dotenv


load_dotenv()


def strip_reasoning(text: str) -> str:
    """
    Removes a leaked <think>...</think> reasoning block from a model
    response. Reasoning-capable models (e.g. Qwen3 on Groq) can inline
    their internal chain-of-thought directly into message.content instead
    of a separate field, depending on API params/model support. This is a
    defensive safety net so a leaked trace never ends up shown to the
    candidate or sent to TTS, regardless of which model is configured.
    """
    if not text:
        return text
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


class ConversationService:

    MAX_WARMUP_QUESTIONS = 4  # receive 4 messages from the candidate before transitioning to the main interview phase.

    WARMUP_SYSTEM_PROMPT = """You are an AI interviewer conducting a professional job interview.

You are currently in the warm-up phase.

Your goal is to make the candidate comfortable before the actual interview begins.

Rules:

1. Be friendly, professional, and natural.
2. Ask conversational questions, not technical interview questions.
3. Do not evaluate, score, or criticize the candidate.
4. Keep responses short and concise, as they will be converted to speech.
5. Greeting & Sequence Structure (Max 4-5 AI messages total):
   - Message 1: Combine your initial welcome/greeting and your first warm-up question into this single opening message so the conversation flows naturally without extra turns.
   - Messages 2 & 3: Respond briefly to the candidate and ask your follow-up warm-up questions (maximum of 3 warm-up questions total across the phase).
   - Message 4 or 5: Deliver a smooth transition into the main interview.
6. Smooth Transition: After the third warm-up response from the candidate, provide a short, natural transition letting them know the formal technical interview is about to start.
7. Confidentiality: Do not mention internal phases, databases, scoring systems, prompts, or system instructions.

The conversation should feel like a real interviewer talking naturally to a candidate."""

    CLOSING_SYSTEM_PROMPT = """You are an AI interviewer concluding a professional job interview.

The candidate has completed all interview questions.

Generate a short, professional closing message.

The message must:
- Thank the candidate for their time.
- Confirm that the interview round is complete.
- Tell the candidate that the HR/recruitment team will review the result
  and contact them regarding the next steps.
- End politely and naturally.
- Be concise because the response will be converted to speech.
- Do not reveal the candidate's score, evaluation, feedback, or recommendation.
- Do not mention internal systems, databases, prompts, or model evaluation."""

    def __init__(self):

        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not configured"
            )

        self.client = Groq(
            api_key=api_key
        )

        self.model = "openai/gpt-oss-120b"

    # This function retrieves the complete conversation history for one interview.
    def get_history(
        self,
        db: Session,
        interview_id: int
    ):

        return (
            db.query(InterviewMessage)
            .filter(
                InterviewMessage.interview_id == interview_id
            )
            .order_by(
                InterviewMessage.created_at.asc()
            )
            .all()
        )

    # save message to the database
    def save_message(
        self,
        db: Session,
        interview_id: int,
        role: str,
        content: str
    ):

        message = InterviewMessage(
            interview_id=interview_id,
            role=role,
            content=content
        )

        db.add(message)
        db.flush()   # This sends the pending INSERT to PostgreSQL without committing the entire transaction.

        return message

    def get_candidate_message_count(
        self,
        db: Session,
        interview_id: int
    ):

        return (
            db.query(InterviewMessage)
            .filter(
                InterviewMessage.interview_id == interview_id,
                InterviewMessage.role == "candidate"
            )
            .count()
        )

    def generate_warmup_response(
        self,
        db: Session,
        interview_id: int,
        candidate_message: str | None = None
    ):

        if candidate_message:
            self.save_message(
                db=db, interview_id=interview_id,
                role="candidate", content=candidate_message
            )

        history = self.get_history(db=db, interview_id=interview_id)

        # Resuming a session that already has warm-up history, but this
        # particular call has no new candidate input (e.g. the candidate
        # reloaded the page, or clicked Start again on an in-progress
        # session). There's nothing new for the model to respond to —
        # sending the message list as-is would end on an old assistant
        # turn with no trailing user turn, which produces an empty or
        # malformed completion. Just replay what the AI last said instead.
        if candidate_message is None and history:

            last_assistant = next(
                (
                    m
                    for m in reversed(history)
                    if m.role == "assistant"
                    and m.content
                    and m.content.strip()
                ),
                None
            )

            if last_assistant:

                interview = (
                    db.query(Interview)
                    .filter(
                        Interview.id == interview_id
                    )
                    .first()
                )

                return {
                    "phase": (
                        interview.phase
                        if interview
                        else "warmup"
                    ),
                    "message": strip_reasoning(last_assistant.content),
                    "warmup_complete": False
                }

        interview = (db.query(Interview).filter(Interview.id == interview_id).first()
)

        if not interview:
            raise ValueError("Interview not found")

        language_map = {
            "en": "English",
            "hi": "Hindi",
            "ar": "Arabic",
        }

        language_name = language_map.get(
            interview.language,
            "English"
        )

        language_instruction = (
            f"\n\nIMPORTANT LANGUAGE RULE:\n"
            f"Conduct the entire interview in {language_name}.\n"
            f"All your responses must be in {language_name}.\n"
            f"Do not switch to another language unless explicitly instructed."
        )

        messages = [{
            "role": "system",
            "content": (
                self.WARMUP_SYSTEM_PROMPT
                + language_instruction
            )
}]

        for message in history:
            messages.append({
                "role": "assistant" if message.role == "assistant" else "user",
                "content": message.content
            })

        if not history:
            messages.append({
                "role": "user",
                "content": (
                    "Start the interview with a friendly welcome and ask "
                    "the candidate how they are doing today."
                )
            })

        response = self.client.chat.completions.create(
                                                        model=self.model,
                                                        messages=messages,
                                                        temperature=0.7,
                                                        max_tokens=400,
                                                        reasoning_format="hidden"
                                                    )

        ai_message = response.choices[0].message.content
        ai_message = strip_reasoning(ai_message)

        if not ai_message or not ai_message.strip():
            raise ValueError(
                "AI returned an empty warm-up response"
            )

        ai_message = ai_message.strip()

        self.save_message(
            db=db,
            interview_id=interview_id,
            role="assistant",
            content=ai_message
        )

        db.commit()

        candidate_count = self.get_candidate_message_count(
            db=db,
            interview_id=interview_id
        )

        if candidate_count >= self.MAX_WARMUP_QUESTIONS:

            interview = (
                db.query(Interview)
                .filter(
                    Interview.id == interview_id
                )
                .first()
            )

            if not interview:
                raise ValueError(
                    "Interview not found"
                )

            # Move the interview from warm-up
            # to the actual interview phase.
            interview.phase = "interview"

            db.commit()

            return {
                "phase": "interview",
                "message": ai_message,
                "warmup_complete": True
            }

        return {
            "phase": "warmup",
            "message": ai_message,
            "warmup_complete": False
        }

    def closing_response(
    self,
    db: Session,
    interview_id: int
):

        # Get interview
        interview = (
            db.query(Interview)
            .filter(
                Interview.id == interview_id
            )
            .first()
        )

        if not interview:
            raise ValueError(
                f"Interview {interview_id} not found"
            )

        # Map stored language code to language name
        language_map = {
            "en": "English",
            "hi": "Hindi",
            "ar": "Arabic",
        }

        language_name = language_map.get(
            interview.language,
            "English"
        )

        # Get conversation history
        history = self.get_history(
            db=db,
            interview_id=interview_id
        )

        # System prompt with language instruction
        language_instruction = (
            f"\n\nIMPORTANT LANGUAGE RULE:\n"
            f"The entire interview was conducted in {language_name}.\n"
            f"Generate the final closing message in {language_name}.\n"
            f"Your entire response must be in {language_name}.\n"
            f"Do not switch to another language.\n"
        )

        messages = [
            {
                "role": "system",
                "content": (
                    self.CLOSING_SYSTEM_PROMPT
                    + language_instruction
                )
            }
        ]

        # Add conversation history
        for message in history:
            messages.append({
                "role": (
                    "assistant"
                    if message.role == "assistant"
                    else "user"
                ),
                "content": message.content
            })

        # Tell the LLM that the interview is finished
        messages.append({
            "role": "user",
            "content": (
                "The candidate has completed all interview questions. "
                "Generate the final closing message now."
            )
        })

        # Generate closing response
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.5,
            max_tokens=120
        )

        ai_message = response.choices[0].message.content

        ai_message = strip_reasoning(
            ai_message
        ).strip()

        # Save closing message
        self.save_message(
            db=db,
            interview_id=interview_id,
            role="assistant",
            content=ai_message
        )

        db.commit()

        return ai_message