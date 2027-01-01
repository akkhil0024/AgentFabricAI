from types import SimpleNamespace
from pydantic import SecretStr
from services.execution_plane.model_gateway.providers import resolve_provider
def test_openrouter_privacy():
    model=SimpleNamespace(provider="openrouter",credential_ref="env://OPENROUTER_API_KEY",endpoint="https://openrouter.ai/api/v1",model_name="test")
    config=resolve_provider(model,SimpleNamespace(openrouter_api_key=SecretStr("test")))
    assert config["extra_body"]["provider"]=={"data_collection":"deny","zdr":True,"require_parameters":True}
