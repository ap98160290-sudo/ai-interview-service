import os

from dotenv import load_dotenv
from groq import Groq


load_dotenv()


groq_client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)


async def generate_tts_bytes(
    text: str,
    language: str
) -> bytes:

    language = language.lower()

    if language == "en":

        model = "canopylabs/orpheus-v1-english"
        voice = "hannah"

    elif language in {"hi", "ar"}:

        model = "canopylabs/orpheus-arabic-saudi"
        voice = "noura"

    else:

        raise ValueError(
            f"Unsupported TTS language: {language}"
        )

    response = groq_client.audio.speech.create(
        model=model,
        voice=voice,
        input=text,
        response_format="wav"
    )

    audio_bytes = response.read()

    print(
        f"Groq TTS | "
        f"language={language} | "
        f"model={model} | "
        f"voice={voice} | "
        f"audio_size={len(audio_bytes)}"
    )

    return audio_bytes