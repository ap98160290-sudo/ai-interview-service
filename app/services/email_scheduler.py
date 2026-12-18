from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime , timedelta , timezone

from app.core.database import SessionLocal
from app.models.interview import Interview
from app.models.interview_analysis import InterviewAnalysis
from app.services.email_service import send_interview_feedback_email


scheduler=AsyncIOScheduler(timezone='UTC')


def schedule_interview_feedback_email(interview_id: int):
    run_at = datetime.now(timezone.utc) + timedelta(seconds=300)

    job_id = f"interview_feedback_{interview_id}"

    # schedule the actual send job (async) to run at the specified time
    scheduler.add_job(
        send_interview_feedback_email_job,
        trigger="date",  #execute this job once  at a specific date/time.(so this is a one time job)
        run_date=run_at,
        args=[interview_id],
        id=job_id,
        replace_existing=True,
        misfire_grace_time=300,
    )

    print(
        f"Interview Feedback email scheduled for interview {interview_id} at {run_at}"
    )


async def send_interview_feedback_email_job(
    interview_id:int
):

    print(
        f"""EMAIL JOB STARTED 
            Interview ID: {interview_id}
         """)

    db=SessionLocal()

    try:

        #get interview
        interview=(db.query(Interview).filter(Interview.id==interview_id).first())

        if not interview:
            print(
                f" Interview with Interview_id {interview_id} not found"
            )
            return


        #get analysis:
        analysis = (
            db.query(InterviewAnalysis)
            .filter(
                InterviewAnalysis.interview_id
                == interview_id
            )
            .first()
        )

        if not analysis:

            print(
                f"No analysis found for "
                f"interview {interview_id}"
            )

            return

        # prevent duplicate email';

        if  analysis.email_sent:

            print(
                f"Email already sent for "
                f"interview {interview_id}"
            )

            return

        # candidate information:
        
        candidate=interview.candidate

        if not candidate:
            print(f"No candidate found for interview id {interview_id}")
            return

        if not candidate.email:
            print(f"candidate has no email for the interview {interview_id}")
            return



        #send email:

        send_interview_feedback_email(
            candidate_email=candidate.email,
            candidate_name=candidate.name,
            position=interview.position,

            overall_score=analysis.overall_score,

            technical_score=(
                analysis.technical_score
            ),

            communication_score=(
                analysis.communication_score
            ),

            strengths=analysis.strengths or [],

            weaknesses=analysis.weaknesses or [],

            summary=analysis.summary
        )

        # mark email as sent
        analysis.email_sent=True
        db.commit()



        print(f"Feedback email sent for interview {interview_id}")

    except Exception as exc:
        db.rollback()
        print("Email delivery failed:", type(exc).__name__)


    finally:
        db.close()




