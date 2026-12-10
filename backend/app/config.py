from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    secret_key: str = "dev-secret-key-change-in-production"
    database_url: str = "sqlite:///./tickets.db"
    cors_origins: str = "http://localhost:5173"
    access_token_expire_hours: int = 8
    gemini_api_key: str = ""
    gemini_model_id: str = "gemini-3.1-flash-lite"
    llm_max_output_tokens: int = 500
    llm_timeout_seconds: float = 15.0
    llm_max_retries: int = 2
    llm_global_timeout_seconds: float = 35.0
    llm_circuit_breaker_threshold: int = 3
    llm_circuit_breaker_reset_seconds: float = 60.0
    budget_clp_total: float = 5000.0
    budget_clp_api: float = 2000.0
    budget_usd_per_clp: float = 0.001
    # Tarifas Gemini Flash Lite (referencia académica etapas 1 y 2)
    # Free Tier = $0 efectivo; estas tarifas estiman el costo equivalente en paid tier
    llm_cost_per_m_input_usd: float = 0.25   # USD por millón tokens entrada
    llm_cost_per_m_output_usd: float = 1.50  # USD por millón tokens salida
    prompt_version: str = "v1"
    active_prompt_file: str = "v1_clasificacion.txt"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]


settings = Settings()
