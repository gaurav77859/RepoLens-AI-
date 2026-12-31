from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    github_token: str = ""
    GEMINI_API_KEY: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gemini-3.5-flash-lite"
    embedding_backend: str = "local"   # local | openai | none
    rerank_enabled: bool = False

    cache_db: str = ".repolens_cache.sqlite"
    checkpoint_db: str = ".repolens_state.sqlite"

    # budgets (tune from measurements, not guesses)
    max_candidates: int = 40
    search_per_query: int = 15
    max_queries: int = 4
    rerank_shortlist: int = 15
    evidence_shortlist: int = 6
    readme_max_chars: int = 6000
    max_source_files: int = 5
    http_timeout_s: float = 10.0
    http_max_retries: int = 3
    llm_max_tokens: int = 1200

    @property
    def openai_api_key(self) -> str:
        return self.GEMINI_API_KEY

    @property
    def llm_base_url(self) -> str:
        if (
            self.llm_model.lower().startswith("gemini")
            and self.openai_base_url.rstrip("/") == "https://api.openai.com/v1"
        ):
            return "https://generativelanguage.googleapis.com/v1beta/openai/"
        return self.openai_base_url

    @property
    def has_llm(self) -> bool:
        return bool(self.openai_api_key)

    @property
    def has_github_token(self) -> bool:
        return bool(self.github_token)


settings = Settings()