"""Configuração da aplicação, lida de variáveis de ambiente e do arquivo `.env`.

Configurações *por tenant* (nível de serviço por classe ABC, ciclo de revisão,
limite de estoque parado, locais de estoque) ficam no banco, não aqui.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuração global do Alfred. Todos os campos podem vir do `.env`."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    alfred_env: Literal["dev", "test", "prod"] = "dev"
    log_level: str = "INFO"

    # SQLite em dev; PostgreSQL + pgvector em produção.
    database_url: str = "sqlite:///./alfred.db"

    # A IA só prioriza, explica e redige. O modelo vem sempre do ambiente,
    # nunca de um nome fixo no código.
    anthropic_api_key: SecretStr | None = None
    anthropic_model: str | None = None

    # Provedor de embeddings do RAG (Fase 4), trocável por configuração.
    embedding_provider: Literal["voyage", "local"] = "local"
    voyage_api_key: SecretStr | None = None

    # Assinatura dos tokens de acesso da API (Fase 6).
    jwt_secret: SecretStr | None = None

    @property
    def ai_enabled(self) -> bool:
        """A camada de IA só fica ativa com chave e modelo configurados."""
        return self.anthropic_api_key is not None and bool(self.anthropic_model)


@lru_cache
def get_settings() -> Settings:
    """Retorna a configuração (cacheada por processo)."""
    return Settings()
