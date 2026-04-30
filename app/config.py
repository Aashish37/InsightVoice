from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the InsightVoice API."""

    app_name: str = "InsightVoice"
    whisper_model_size: str = "base"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    upload_dir: Path = Path("storage/uploads")
    max_keywords: int = 12
    summary_sentences: int = 5

    model_config = SettingsConfigDict(env_prefix="INSIGHTVOICE_", env_file=".env")


@lru_cache
def get_settings() -> Settings:
    return Settings()
