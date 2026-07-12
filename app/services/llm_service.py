"""
Talks to Groq's API to get the final chat answer.

Groq gives fast, free access to good open models like Llama 3.3.
You just need a free API key from https://console.groq.com/keys
(see the README for the exact steps).
"""

from groq import Groq

from app.config import settings
from app.utils.logger import logger

_client = None


def get_groq_client() -> Groq:
    global _client
    if _client is None:
        if not settings.groq_api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Add it to your .env file. "
                "Get a free key at https://console.groq.com/keys"
            )
        _client = Groq(api_key=settings.groq_api_key)
    return _client


def generate_answer(messages: list[dict]) -> str:
    client = get_groq_client()
    try:
        response = client.chat.completions.create(
            model=settings.groq_model,
            messages=messages,
            temperature=0.3,
            max_tokens=1024,
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"Groq API call failed: {e}")
        raise RuntimeError(f"Failed to get a response from the LLM: {e}")
