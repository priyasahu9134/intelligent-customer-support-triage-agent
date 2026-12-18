import os
from pathlib import Path

from dotenv import dotenv_values
from pydantic import BaseModel, Field, SecretStr


ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseModel):
    api_key: SecretStr = Field(min_length=1)
    model: str = Field(min_length=1)
    timeout: float = Field(gt=0, allow_inf_nan=False)
    retries: int = Field(ge=0, le=2)


def load_settings() -> Settings:
    values = {**dotenv_values(ENV_FILE, interpolate=False), **os.environ}
    return Settings(
        api_key=(values.get("GROQ_API_KEY") or "").strip(),
        model=(values.get("GROQ_MODEL") or "").strip(),
        timeout=values.get("LLM_TIMEOUT_SECONDS", "30"),
        retries=values.get("LLM_MAX_RETRIES", "2"),
    )
