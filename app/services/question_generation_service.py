import json

from groq import Groq

from app.core.config import settings


# ============================================================
# GROQ CLIENT
# ============================================================

groq_client = Groq(
    api_key=settings.GROQ_API_KEY
)


# ============================================================
# QUESTION GENERATION SERVICE
# ============================================================

class QuestionGenerationService:

    MODEL = "openai/gpt-oss-120b"

    LANGUAGE_NAMES = {
        "en": "English",
        "hi": "Hindi",
        "ar": "Arabic",
    }

    # ========================================================
    # GENERATE QUESTIONS
    # ========================================================

    def generate_questions(
        self,
        position: str,
        language: str,
        cv_text: str | None = None,
        number_of_questions: int = 10,
    ) -> list[str]:

        # BASIC VALIDATION

        position = position.strip()
        language = language.strip().lower()

        if not position:
            raise ValueError(
                "Position is required to generate interview questions."
            )

        if not language:
            raise ValueError(
                "Language is required to generate interview questions."
            )

        if number_of_questions <= 0:
            raise ValueError(
                "Number of questions must be greater than zero."
            )

        # LANGUAGE

        language_name = self.LANGUAGE_NAMES.get(
            language,
            language
        )

        # BASE PROMPT

        prompt = f"""
Generate exactly {number_of_questions} interview questions.

INTERVIEW POSITION:
{position}

INTERVIEW LANGUAGE:
{language_name}

REQUIREMENTS:

1. Generate questions specifically for the "{position}" position.
2. Every question MUST be written in {language_name}.
3. Questions must be relevant to the candidate's role.
4. Include a reasonable mixture of:
   - technical knowledge
   - practical experience
   - problem solving
   - role-specific concepts
5. Avoid generic questions unrelated to the position.
6. Avoid duplicate or nearly identical questions.
7. Questions must be suitable for a professional job interview.
8. Questions must be clear and understandable when spoken by an AI interviewer.
9. Do not provide answers.
10. Do not provide explanations.
11. Do not number the questions.
12. Do not create an interview guide.
13. Do not create a prompt template.
14. Only provide the question that could be answered verbally and does not include things like write a query or write a code.

RETURN FORMAT:

Return ONLY a valid JSON array containing exactly
{number_of_questions} strings.

Example:

[
    "Question 1",
    "Question 2",
    "Question 3"
]

Do not return anything before or after the JSON array.
Do not use markdown code fences.
"""

        # OPTIONAL CV

        if cv_text and cv_text.strip():

            prompt += f"""

CANDIDATE CV:

{cv_text.strip()}

ADDITIONAL CV-BASED REQUIREMENTS:

1. Use the candidate's CV when generating questions.
2. Questions must be relevant to both:
   - the "{position}" position
   - the candidate's actual CV 
3. Ask about technologies, projects, responsibilities,
   experience, and skills mentioned in the CV where appropriate.
4. Do not invent experience that is not present in the CV.
5. Use CV information to verify the candidate's claimed
   knowledge and experience.
6. Do not make every question directly reference the CV.
7. Maintain a balance between position-specific questions
   and CV-specific questions.
"""

        # LLM CALL

        try:

            response = groq_client.chat.completions.create(
                model=self.MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are the interview question "
                            "generation engine inside an AI "
                            "interview platform. "
                            "Generate the interview questions "
                            "directly. "
                            "Never create a prompt template. "
                            "Never create an interview guide. "
                            "Return only the requested JSON array."
                        )
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.4,
                max_tokens=2000,
            )

        except Exception as exc:

           

            raise

        # EXTRACT RESPONSE

        content = (
            response
            .choices[0]
            .message
            .content
            .strip()
        )

        

        # REMOVE MARKDOWN CODE FENCES

        if content.startswith("```json"):

            content = (
                content
                .replace("```json", "", 1)
                .strip()
            )

            if content.endswith("```"):
                content = content[:-3].strip()

        elif content.startswith("```"):

            content = (
                content
                .replace("```", "")
                .strip()
            )

        # PARSE JSON

        try:

            questions = json.loads(content)

        except json.JSONDecodeError as exc:

            raise ValueError(
                "LLM returned invalid question JSON."
            ) from exc

        # VALIDATE RESPONSE TYPE

        if not isinstance(questions, list):

            raise ValueError(
                "LLM response must be a list of questions."
            )

        # VALIDATE QUESTION COUNT

        if len(questions) != number_of_questions:

            raise ValueError(
                f"Expected {number_of_questions} questions, "
                f"but received {len(questions)}."
            )

        # VALIDATE EACH QUESTION

        cleaned_questions = []

        for index, question in enumerate(
            questions,
            start=1
        ):

            if not isinstance(question, str):

                raise ValueError(
                    f"Question {index} must be a string."
                )

            question = question.strip()

            if not question:

                raise ValueError(
                    f"Question {index} cannot be empty."
                )

            cleaned_questions.append(question)

        


        return cleaned_questions