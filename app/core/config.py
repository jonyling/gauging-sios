"""Application settings loaded from environment and config files."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root (parent of app/)
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM Providers (Google Gemini or xAI Grok via OpenAI-compatible API)
    gemini_api_key: str = ""
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    gemini_model: str = "gemini-3.5-flash-lite"

    # xAI / Grok
    xai_api_key: str = ""
    xai_base_url: str = "https://api.x.ai/v1"
    xai_model: str = "grok-4.3"

    # API server
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    api_base_url: str = "http://127.0.0.1:8000"

    # Hermes
    hermes_enabled: bool = False
    hermes_model: str = "grok-4.3"
    hermes_max_iterations: int = 15
    hermes_skip_memory: bool = True

    # Paths
    datasheets_dir: Path = PROJECT_ROOT / "data" / "datasheets"
    price_lists_dir: Path = PROJECT_ROOT / "data" / "price_lists"
    vector_store_dir: Path = PROJECT_ROOT / "data" / "vector_store"
    proposals_dir: Path = PROJECT_ROOT / "data" / "proposals"
    ontology_dir: Path = PROJECT_ROOT / "ontology"

    # RAG
    embedding_model: str = "all-MiniLM-L6-v2"
    rag_top_k: int = 8

    # Company
    company_name: str = "Gauging & Automation Pte Ltd"
    company_website: str = "https://www.gauging.com.sg/"

    @property
    def active_llm_provider(self) -> str:
        if self.gemini_api_key.strip():
            return "Google Gemini"
        if self.xai_api_key.strip():
            return "xAI Grok"
        return "None (Offline Fallback)"

    @property
    def active_llm_api_key(self) -> str:
        if self.gemini_api_key.strip():
            return self.gemini_api_key.strip()
        return self.xai_api_key.strip()

    @property
    def active_llm_base_url(self) -> str:
        if self.gemini_api_key.strip():
            return self.gemini_base_url
        return self.xai_base_url

    @property
    def active_llm_model(self) -> str:
        if self.gemini_api_key.strip():
            return self.gemini_model
        if self.xai_api_key.strip():
            return self.xai_model
        return "offline-template"

    @property
    def llm_available(self) -> bool:
        return bool(self.active_llm_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
