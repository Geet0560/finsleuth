from functools import lru_cache
import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

if not os.getenv("SEC_CONTACT_EMAIL"):
    try:
        import streamlit as st

        secret_email = st.secrets.get("SEC_CONTACT_EMAIL")
        if secret_email:
            os.environ["SEC_CONTACT_EMAIL"] = str(secret_email)
    except Exception:
        pass


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", extra="ignore")

    sec_contact_email: str = "you@example.com"
    cache_dir: Path = ROOT_DIR / "data" / "cache"
    max_filings_per_company: int = Field(default=5, ge=1, le=20)
    top_k: int = Field(default=5, ge=1, le=20)
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    sec_request_interval: float = Field(default=0.4, ge=0.34, le=5)
    max_upload_bytes: int = Field(default=10 * 1024 * 1024, ge=1024)

    @property
    def cache_path(self) -> Path:
        path = self.cache_dir
        if not path.is_absolute():
            path = ROOT_DIR / path
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
