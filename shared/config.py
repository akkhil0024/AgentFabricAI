'''Centralized Configuration Management
This code implements a centralized, validated and cached configuration management system for your AgentFabric AI platform.

It is part of the foundation of an enterprise AI platform, where operational configurations, agent execution limits, database connections, model credentials and environment-specific settings are managed independently of business logic.

It addresses six important engineering requirements:
- Externalized configuration using YAML.
- Environment-specific configuration using .env and environment variables.
- Configuration validation using Pydantic.
- Protection against accidental exposure of sensitive credentials.
- Agent execution and resource limits.
- Configuration caching to avoid repeated file reads and validation.
'''
from functools import lru_cache
from pathlib import Path
from pydantic import BaseModel, Field

import yaml

from pydantic import Field, SecretStr
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
    YamlConfigSettingsSource
)


ROOT_DIR = Path(__file__).resolve().parents[1]


class TenantDefaults(BaseModel):

    max_concurrent_runs: int = Field(
        default=10, gt=0
    )

    daily_token_limit: int = Field(
        default=100000, gt=0
    )

    max_agent_steps: int = Field(
        default=10, gt=0
    )

    max_tool_calls: int = Field(
        default=5, ge=0
    )

    max_context_tokens: int = Field(
        default=8192, gt=0
    )

    daily_budget_cents: int = Field(
        default=1000, ge=0
    )

    require_human_approval: bool = True


class Settings(BaseSettings):

    entra_tenant_id: str | None = None
    entra_client_id: str | None = None
    entra_allowed_client_id: str | None = None
    security_memberships_file: str = "configs/security-memberships.local.yaml"

    app_name: str = "AgentFabric AI"
    app_version: str = "0.1.0"
    environment: str = "development"

    azure_openai_api_version: str = "2024-10-21"

    log_level: str = "INFO"

    workflow_ttl_seconds: int = Field(
    default=86400,
    gt=0
    )

    max_agent_steps: int = Field(default=10, gt=0)
    max_tool_calls: int = Field(default=5, gt=0)
    max_context_tokens: int = Field(default=8192, gt=0)

    redis_url: str = "redis://localhost:6379/0"

    opa_url: str = "http://localhost:8181"

    max_global_concurrent_runs: int = Field(default=50, gt=0)
    max_workflow_tokens: int = Field(default=20000, gt=0, le=10**12)
    max_workflow_seconds: int = Field(default=300, gt=0, le=3600)
    model_token_rates_microusd: dict[str, tuple[int, int]] = Field(default_factory=dict)
    model_fallbacks: dict[str, list[str]] = Field(default_factory=dict)
    circuit_failure_threshold: int = Field(default=5, gt=0)
    circuit_cooldown_seconds: int = Field(default=30, gt=0)

    temporal_address: str = "localhost:7233"

    temporal_namespace: str = "default"

    request_timeout_seconds: int = Field(
        default=30, gt=0
    )

    tenant_defaults: TenantDefaults = Field(
    default_factory=TenantDefaults
    )

    database_url: SecretStr | None = None
    openrouter_api_key: SecretStr | None = None

    azure_openai_endpoint: str | None = None
    azure_openai_api_key: SecretStr | None = None

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        yaml_file=ROOT_DIR / "configs/platform.yaml",
        extra="ignore",
        env_ignore_empty=True
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls,
        init_settings,
        env_settings,
        dotenv_settings,
        file_secret_settings
    ):
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            file_secret_settings,
            YamlConfigSettingsSource(settings_cls)
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()