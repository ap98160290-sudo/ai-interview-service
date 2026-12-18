import json
import os

from dotenv import load_dotenv
from fastapi import HTTPException
from groq import AsyncGroq
from sqlalchemy.orm import Session

from app.models.interview import Interview
from app.models.interview_analysis import InterviewAnalysis
from app.models.interview_questions import InterviewQuestion
from app.schemas.interview_analysis import InterviewAnalysisResult
from app.services.email_scheduler import schedule_interview_feedback_email

load_dotenv()

groq_client = AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))


class InterviewAnalyzer:

    @staticmethod
    def collect_interview_data(db: Session, interview_id: int):

        interview = (
            db.query(Interview)
            .filter(Interview.id == interview_id)
            .first()
        )

        if not interview:
            raise HTTPException(status_code=404, detail="Interview Not Found")

        questions = (
            db.query(InterviewQuestion)
            .filter(InterviewQuestion.interview_id == interview_id)
            .order_by(InterviewQuestion.order)
            .all()
        )

        interview_data = []

        for iq in questions:

            # Skip questions that don't have answers yet.
            if not iq.answer:
                continue

            answer = iq.answer
            evaluation = answer.evaluation

            interview_data.append({
                "question_order": iq.order,
                "question": iq.question_text ,
                "answer": answer.transcript,
                "evaluation": {
                    "overall_score": (
                        evaluation.overall_score if evaluation else None
                    ),
                    "feedback": (
                        evaluation.feedback if evaluation else None
                    ),
                },
            })

        return {
            "interview_id": interview.id,
            "position": interview.position,
            "total_questions": len(interview_data),
            "questions": interview_data,
        }

    @staticmethod
    async def analyze(db: Session, interview_id: int):

        # -----------------------------------------------------------------
        # Check for an existing analysis FIRST, before doing any of the
        # (costly) data collection or Groq call. Previously this check ran
        # only after the LLM call had already completed, meaning a repeat
        # request would still pay for a full analysis it was about to
        # discard. 409 Conflict is also the correct status here — 404 means
        # "not found", which is the opposite of what's actually being
        # reported (a resource that already exists).
        # -----------------------------------------------------------------
        existing_analysis = (
            db.query(InterviewAnalysis)
            .filter(InterviewAnalysis.interview_id == interview_id)
            .first()
        )

        if existing_analysis:
            raise HTTPException(
                status_code=409,
                detail="Interview analysis already exists",
            )

        # Collecting complete interview details.
        interview_data = InterviewAnalyzer.collect_interview_data(
            db=db, interview_id=interview_id
        )

        if not interview_data["questions"]:
            raise HTTPException(
                status_code=404, detail="No Answered Questions Found"
            )

        # Building interview context.
        interview_text = ""

        for item in interview_data["questions"]:

            evaluation = item["evaluation"]

            interview_text += f"""
Question {item["question_order"]}:

Question:
{item["question"]}

Candidate Answer:
{item["answer"]}

Individual Evaluation Score:
{evaluation["overall_score"]}

Individual Evaluation Feedback:
{evaluation["feedback"]}

---------------------------------
"""

        # Prompt.
        prompt = f"""
You Are A Experienced Technical Interviewer,

Perform an overall assessment of the candidate based on their complete interview.

Position:
{interview_data["position"]}

You have access to all interview questions, all candidate answers, and the
individual evaluation of each answer.
Do NOT evaluate the candidate based on only one answer.

Analyze the complete interview and identify patterns
across the candidate's answers.

Evaluate the candidate on:

1. Technical knowledge

Consider:
- Technical correctness
- Understanding of concepts
- Depth of knowledge
- Practical understanding
- Ability to explain technical concepts

2. Communication

Consider:
- Clarity
- Structure
- Coherence
- Ability to explain ideas
- Professional communication

3. Overall performance

Consider the candidate's complete performance across
the entire interview.

The individual scores and feedback are supporting
information. Do not simply calculate an average of them.

Identify recurring strengths and weaknesses.

The overall_score, technical_score and
communication_score must each be an integer from 0 to 10.

The recommendation is an INTERNAL assessment for the
interviewing team. It must NOT be written as a message
to the candidate and should not be included in the
candidate's email.

Interview data:

{interview_text}
"""

        # Groq call.
        try:
            response = await groq_client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert technical interview evaluator.",
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                # Previously unset — relying on whatever the account's
                # default output limit happens to be risks the response
                # getting truncated mid-JSON on longer interviews, which
                # would fail json.loads() below with no clear error.
                max_tokens=1200,
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "interview_analysis",
                        "strict": True,
                        "schema": InterviewAnalysisResult.model_json_schema(),
                    },
                },
            )

        except Exception as exc:
            print("Interview Analysis Error:", type(exc).__name__)
            raise

        # Parse response.
       
        content = response.choices[0].message.content

        try:
            result = InterviewAnalysisResult.model_validate(json.loads(content))
        except (json.JSONDecodeError, ValueError) as exc:
            print("Interview Analysis Parse Error:", type(exc).__name__)
            raise HTTPException(
                status_code=502,
                detail="Interview analysis failed — the model returned an invalid response. Please retry.",
            ) from exc

        # Save analysis.
        analysis = InterviewAnalysis(
            interview_id=interview_id,
            overall_score=result.overall_score,
            technical_score=result.technical_score,
            communication_score=result.communication_score,
            strengths=result.strengths,
            weaknesses=result.weaknesses,
            summary=result.summary,
            recommendation=result.recommendation,
        )

        db.add(analysis)
        db.commit()
        db.refresh(analysis)
       

        # schedule sending feedback email to candidate
        try:
            schedule_interview_feedback_email(interview_id)
        except Exception:
            # don't fail analysis if scheduling fails; log and continue
            print(f"Failed to schedule feedback email for interview {interview_id}")

        return analysis