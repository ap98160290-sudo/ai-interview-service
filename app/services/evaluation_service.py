import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)


async def evaluate_answer(question: str, answer: str):

    if not answer or not answer.strip():
        return 0, "No answer provided"

    prompt = f"""
You are a technical interviewer.

Evaluate the candidate's answer.

Question:
{question}

Answer:
{answer}

Give:
1. Score (0-10)
2. Feedback (clear, professional, concise)

Respond ONLY in valid JSON:
{{
  "score": int,
  "feedback": "string"
}}
"""

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.3
        )

        content = response.choices[0].message.content

        result = json.loads(content)

        return result["score"], result["feedback"]

    except Exception as e:
        print("Evaluation error:", type(e).__name__)
        return 5, "Could not evaluate properly"