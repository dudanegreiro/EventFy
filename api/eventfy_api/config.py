from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


DEFAULT_CORS_ORIGINS = (
    "http://localhost:5500,http://127.0.0.1:5500,"
    "http://localhost:5173,http://127.0.0.1:5173"
)


def parse_cors_origins(raw: str | None) -> list[str]:
    """Converte CORS_ORIGINS separado por virgula em lista limpa."""
    source = raw if raw is not None and raw.strip() else DEFAULT_CORS_ORIGINS
    origins = [origin.strip() for origin in source.split(",") if origin.strip()]
    return origins or [origin.strip() for origin in DEFAULT_CORS_ORIGINS.split(",")]


class Settings(BaseSettings):
    url_do_banco: str
    chave_secreta_jwt: SecretStr
    duracao_token_minutos: int = 30
    local_dos_arquivos: Path = Path("./uploads")
    versao_app: str = "1.0.0"
    ambiente: str = "desenvolvimento"
    nivel_log: str = "INFO"
    cors_origins: str = DEFAULT_CORS_ORIGINS

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @field_validator("chave_secreta_jwt")
    @classmethod
    def validate_jwt_secret(cls, value: SecretStr) -> SecretStr:
        secret = value.get_secret_value()
        if len(secret) < 32 or secret.startswith("GERAR_"):
            raise ValueError(
                "CHAVE_SECRETA_JWT deve ser um segredo aleatorio de pelo menos 32 caracteres"
            )
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
