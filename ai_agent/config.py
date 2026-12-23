
import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")


def get_settings() -> tuple[str, str]:
    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL")

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is not configured."
        )

    if not model:
        raise ValueError(
            "GEMINI_MODEL is not configured."
        )

    return api_key, model
