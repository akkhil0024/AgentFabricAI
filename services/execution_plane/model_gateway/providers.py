from fastapi import HTTPException

from shared.config import Settings

from services.control_plane.resource_registry.models import (
    ModelDeployment
)


def resolve_provider(
    model: ModelDeployment,
    settings: Settings
) -> dict:

    if model.provider == "azure_openai":

        key = settings.azure_openai_api_key
        endpoint = settings.azure_openai_endpoint

        if not key or not endpoint:
            raise HTTPException(
                503,
                "Azure OpenAI not configured"
            )

        if (
            model.credential_ref
            != "env://AZURE_OPENAI_API_KEY"
            or model.endpoint.rstrip("/")
            != endpoint.rstrip("/")
            or not endpoint.startswith("https://")
        ):
            raise HTTPException(
                403,
                "Invalid Azure provider configuration"
            )

        return {
            "model": f"azure/{model.deployment_name}",
            "api_base": endpoint,
            "api_key": key.get_secret_value(),
            "api_version":
                settings.azure_openai_api_version
        }

    if model.provider == "openrouter":

        key = settings.openrouter_api_key

        if not key:
            raise HTTPException(
                503,
                "OpenRouter not configured"
            )

        if (
            model.credential_ref
            != "env://OPENROUTER_API_KEY"
            or model.endpoint.rstrip("/")
            != "https://openrouter.ai/api/v1"
        ):
            raise HTTPException(
                403,
                "Invalid OpenRouter configuration"
            )

        return {
            "model": f"openrouter/{model.model_name}",
            "api_base": "https://openrouter.ai/api/v1",
            "extra_body": {"provider": {"data_collection": "deny", "zdr": True, "require_parameters": True}},
            "api_key": key.get_secret_value()
        }

    raise HTTPException(
        400,
        "Model provider not yet supported"
    )