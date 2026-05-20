from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    ELEVENLABS_API_KEY: str = ""
    ELEVENLABS_VOICE_ID: str = ""
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174"

    VECTOR_DB_PATH: str = "./backend/data/chroma"
    VECTOR_COLLECTION_NAME: str = "joe_knowledge_ollama"
    PERSONA_PROMPT_PATH: str = "./backend/data/persona/system_prompt.md"
    PERSONA_PROFILE_PATH: str = "./backend/data/persona/profile.json"
    KNOWLEDGE_PATH: str = "./backend/data/knowledge"
    OPENAI_VECTOR_STORE_ID: str = ""
    RETRIEVAL_MODE: str = "local"  # local | remote | hybrid
    LOCAL_TOP_K: int = 5
    REMOTE_TOP_K: int = 5
    EXPERIMENTAL_PORTRAIT_MVP_ENABLED: bool = False

    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    OLLAMA_EMBED_MODEL: str = "nomic-embed-text"
    OLLAMA_CHAT_MODEL: str = "llama3-plus:latest"
    OLLAMA_CHAT_TEMPERATURE: float = 0.7

    EXPORT_DIR: str = "./backend/data/knowledge/openai_vector_store"

    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("OPENAI_BASE_URL", mode="before")
    @classmethod
    def normalize_base_url(cls, value):
        if value is None:
            return "https://api.openai.com/v1"
        if isinstance(value, str) and not value.strip():
            return "https://api.openai.com/v1"
        return value

    @field_validator("OLLAMA_BASE_URL", mode="before")
    @classmethod
    def normalize_ollama_base_url(cls, value):
        if value is None:
            return "http://127.0.0.1:11434"
        if isinstance(value, str) and not value.strip():
            return "http://127.0.0.1:11434"
        return value.rstrip("/")

    @property
    def cors_origins(self) -> List[str]:
        configured = [x.strip() for x in self.CORS_ORIGINS.split(",") if x.strip()]
        dev_defaults = [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5174",
        ]
        merged = []
        for origin in configured + dev_defaults:
            if origin not in merged:
                merged.append(origin)
        return merged

    @staticmethod
    def resolve_path(value: str) -> Path:
        p = Path(value)
        return p if p.is_absolute() else (PROJECT_ROOT / p).resolve()

    @property
    def vector_db_path(self) -> Path:
        return self.resolve_path(self.VECTOR_DB_PATH)

    @property
    def persona_prompt_path(self) -> Path:
        return self.resolve_path(self.PERSONA_PROMPT_PATH)

    @property
    def persona_profile_path(self) -> Path:
        return self.resolve_path(self.PERSONA_PROFILE_PATH)

    @property
    def knowledge_path(self) -> Path:
        return self.resolve_path(self.KNOWLEDGE_PATH)

    @property
    def export_dir_path(self) -> Path:
        return self.resolve_path(self.EXPORT_DIR)


settings = Settings()
