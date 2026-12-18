import json
import smtplib
from html import escape
from email.message import EmailMessage

from groq import Groq

from app.core.config import settings


# ============================================================
# GROQ CLIENT
# ============================================================

groq_client = Groq(
    api_key=settings.GROQ_API_KEY
)


# ============================================================
# LANGUAGE CONFIGURATION
# ============================================================

LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi",
    "ar": "Arabic",
}


# ============================================================
# TRANSLATE EMAIL
# ============================================================

def convert_message_to_selected_language(
    subject: str,
    body: str,
    language: str,
) -> tuple[str, str]:

    language = language.lower()

    language_name = LANGUAGE_NAMES.get(
        language,
        "English"
    )

    # No translation required for English
    if language == "en":
        return subject, body

    # ========================================================
    # TRANSLATE SUBJECT
    # ========================================================

    subject_prompt = f"""
Translate this email subject into {language_name}.

Rules:
1. Preserve the exact meaning.
2. Do not add information.
3. Do not remove information.
4. Return ONLY the translated subject.
5. Do not use quotation marks.
6. Do not add explanations.

Subject:
{subject}
"""

    # ========================================================
    # TRANSLATE HTML BODY
    # ========================================================

    body_prompt = f"""
Translate the following HTML email into {language_name}.

IMPORTANT RULES:

1. Translate ONLY the human-readable text.
2. Preserve ALL HTML tags.
3. Preserve the exact HTML structure.
4. Do NOT remove HTML tags.
5. Do NOT add HTML tags.
6. Do NOT modify HTML attributes.
7. Do NOT modify URLs.
8. Do NOT modify href values.
9. Preserve <strong> tags.
10. Preserve <u> tags.
11. Preserve <h2> and <h3> tags.
12. Preserve <p> tags.
13. Preserve <ul> and <li> tags.
14. Preserve <a> tags.
15. Preserve <br> tags.
16. Do not translate the candidate's name.
17. Do not translate technical terms unnecessarily.
18. Do not change numbers.
19. Do not change scores.
20. Do not change dates.
21. Do not add information.
22. Do not remove information.
23. Return ONLY the translated HTML.
24. Do NOT wrap the response in markdown code fences.
25. Do NOT provide any explanation.

HTML EMAIL:

{body}
"""

    try:

        # TRANSLATE SUBJECT

        subject_response = groq_client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a professional email translator. "
                        "Return only the translated subject."
                    )
                },
                {
                    "role": "user",
                    "content": subject_prompt
                }
            ],
            temperature=0.1,
            max_tokens=100,
        )

        translated_subject = (
            subject_response
            .choices[0]
            .message
            .content
            .strip()
        )

        # TRANSLATE HTML BODY

        body_response = groq_client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a professional HTML email translator. "
                        "Translate the visible text while preserving "
                        "the HTML structure exactly. "
                        "Return only HTML."
                    )
                },
                {
                    "role": "user",
                    "content": body_prompt
                }
            ],
            temperature=0.1,
            max_tokens=2000,
        )

        translated_body = (
            body_response
            .choices[0]
            .message
            .content
            .strip()
        )

        # REMOVE MARKDOWN CODE FENCES IF MODEL ADDS THEM

        if translated_body.startswith("```html"):

            translated_body = (
                translated_body
                .replace("```html", "", 1)
                .strip()
            )

            if translated_body.endswith("```"):
                translated_body = (
                    translated_body[:-3]
                    .strip()
                )

        elif translated_body.startswith("```"):

            translated_body = (
                translated_body
                .replace("```", "")
                .strip()
            )

        # VALIDATE BASIC OUTPUT

        if not translated_subject:
            raise ValueError(
                "Translated subject is empty"
            )

        if not translated_body:
            raise ValueError(
                "Translated body is empty"
            )

       

        return (
            translated_subject,
            translated_body
        )

    except Exception as exc:

        print("Email translation failed:", type(exc).__name__)
        # print(exc)

        # Keep the original email as fallback
        return subject, body

# ============================================================
# SEND EMAIL
# ============================================================

def send_email(
    subject: str,
    body: str,
    recipient: str,
):
    """
    Send an HTML email with a plain-text fallback.
    """

    message = EmailMessage()

    message["Subject"] = subject
    message["From"] = settings.SMTP_FROM_EMAIL
    message["To"] = recipient

    # Plain-text fallback

    message.set_content(
        "This email contains HTML content. "
        "Please use an email client that supports HTML."
    )

    # HTML version

    message.add_alternative(
        body,
        subtype="html"
    )

    # SMTP

    with smtplib.SMTP(
        settings.SMTP_HOST,
        settings.SMTP_PORT
    ) as server:

        server.starttls()

        server.login(
            settings.SMTP_USERNAME,
            settings.SMTP_PASSWORD
        )

        server.send_message(message)


# ============================================================
# INTERVIEW INVITATION EMAIL
# ============================================================

def send_interview_invitation(
    candidate_name: str,
    candidate_email: str,
    meeting_link: str,
    position: str | None = None,
    language: str = "en",
):

    subject = "Your AI Interview Invitation"

    safe_candidate_name = escape(
        candidate_name
    )

    safe_position = escape(
        position or "Not specified"
    )

    safe_meeting_link = escape(
        meeting_link,
        quote=True
    )

    body = f"""
<!DOCTYPE html>
<html>
<body>

    <h2>
        AI Interview Invitation
    </h2>

    <p>
        Hello <strong>{safe_candidate_name}</strong>,
    </p>

    <p>
        You have been invited to complete an
        <strong>AI interview</strong>.
    </p>

    <p>
        <strong>Position:</strong>
        {safe_position}
    </p>

    <p>
        <strong>Interview Language:</strong>
        {LANGUAGE_NAMES.get(language, "English")}
    </p>

    <p>
        <strong><u>Interview Link</u></strong>
    </p>

    <p>
        <a href="{safe_meeting_link}">
            <strong>Join Interview</strong>
        </a>
    </p>

    <p>
        You can join the interview using a supported
        web browser.
    </p>

    <p>
        <strong>Please make sure:</strong>
    </p>

    <ul>
        <li>Your microphone is working.</li>
        <li>Your camera is available if required.</li>
        <li>You have a stable internet connection.</li>
        <li>You are in a quiet environment.</li>
    </ul>

    <p>
        When you are ready, open the interview link above.
    </p>

    <p>
        Best regards,<br>
        <strong>AI Interview Team</strong>
    </p>

</body>
</html>
"""

    # Translate subject and HTML body
    subject, body = convert_message_to_selected_language(
        subject=subject,
        body=body,
        language=language,
    )

    # Send email
    send_email(
        subject=subject,
        body=body,
        recipient=candidate_email,
    )


# ============================================================
# INTERVIEW FEEDBACK EMAIL
# ============================================================

def send_interview_feedback_email(
    candidate_name: str,
    candidate_email: str,
    position: str,
    overall_score: int,
    technical_score: int,
    communication_score: int,
    strengths: list,
    weaknesses: list,
    summary: str,
    language: str = "en",
):

    subject = "Interview Assessment"

    safe_candidate_name = escape(
        candidate_name
    )

    safe_position = escape(
        position
    )

    # Strengths

    strengths_html = "".join(
        f"<li>{escape(str(strength))}</li>"
        for strength in strengths
    )

    if not strengths_html:
        strengths_html = (
            "<li>No strengths recorded.</li>"
        )

    # Weaknesses

    weaknesses_html = "".join(
        f"<li>{escape(str(weakness))}</li>"
        for weakness in weaknesses
    )

    if not weaknesses_html:
        weaknesses_html = (
            "<li>No areas for improvement recorded.</li>"
        )

    # Summary

    safe_summary = escape(
        str(summary)
    )

    # HTML body

    body = f"""
<!DOCTYPE html>
<html>
<body>

    <h2>
        Interview Assessment
    </h2>

    <p>
        Hello <strong>{safe_candidate_name}</strong>,
    </p>

    <p>
        Thank you for completing your AI interview for the
        <strong>{safe_position}</strong> position.
    </p>

    <p>
        Your <strong>interview assessment</strong>
        is now available.
    </p>

    <h2>
        Interview Performance
    </h2>

    <p>
        <strong>Overall Score:</strong>
        {overall_score}/10
    </p>

    <p>
        <strong>Technical Score:</strong>
        {technical_score}/10
    </p>

    <p>
        <strong>Communication Score:</strong>
        {communication_score}/10
    </p>

    <h3>
        <u>Strengths</u>
    </h3>

    <ul>
        {strengths_html}
    </ul>

    <h3>
        <u>Areas for Improvement</u>
    </h3>

    <ul>
        {weaknesses_html}
    </ul>

    <h3>
        <u>Overall Summary</u>
    </h3>

    <p>
        {safe_summary}
    </p>

    <p>
        Thank you for taking the time to complete
        the interview.
    </p>

    <p>
        Best regards,<br>
        <strong>AI Interview Team</strong>
    </p>

</body>
</html>
"""

    # Translate subject and HTML body
    subject, body = convert_message_to_selected_language(
        subject=subject,
        body=body,
        language=language,
    )

    # Send email
    send_email(
        subject=subject,
        body=body,
        recipient=candidate_email,
    )