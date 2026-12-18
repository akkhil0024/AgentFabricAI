from functools import lru_cache
from pathlib import Path
from uuid import UUID
import jwt
import yaml
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from shared.config import get_settings
from .identity import Principal

bearer = HTTPBearer(auto_error=False)

@lru_cache(maxsize=4)
def jwks(tenant: str):
    return jwt.PyJWKClient(
        f"https://login.microsoftonline.com/{tenant}/discovery/v2.0/keys",
        timeout=5,
    )

def verify_token(token: str, tenant: str, audience: str, client: str, key):
    claims = jwt.decode(token, key, algorithms=["RS256"], audience=audience,
                        issuer=f"https://login.microsoftonline.com/{tenant}/v2.0",
                        options={"require": ["exp", "iat", "nbf", "iss", "aud",
                                             "oid", "tid", "azp", "scp", "ver"]})
    if (claims["tid"] != tenant or claims["azp"] != client or claims["ver"] != "2.0"
            or not isinstance(claims["scp"], str)):
        raise jwt.InvalidTokenError("Invalid delegated identity")
    UUID(claims["oid"])
    return claims

def resolve_membership(user_id: str):
    settings = get_settings()
    try:
        data = yaml.safe_load(Path(settings.security_memberships_file).read_text())
        entry = data["memberships"][user_id]
        tenant = entry["tenant_id"]
        scopes = frozenset(entry["scopes"])
        agents = frozenset(entry["agents"])
        if not isinstance(tenant, str) or not tenant or ":" in tenant:
            raise ValueError
        if not all(isinstance(x, str) for x in scopes | agents):
            raise ValueError
        return tenant, scopes, agents
    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError):
        raise HTTPException(403, "Membership unavailable") from None

def authenticate_token(token: str):
    s = get_settings()
    try:
        tenant, audience, client = map(lambda x: str(UUID(x)),
                                      (s.entra_tenant_id, s.entra_client_id,
                                       s.entra_allowed_client_id))
    except (TypeError, ValueError, AttributeError):
        raise HTTPException(503, "Identity provider not configured") from None
    try:
        key = jwks(tenant).get_signing_key_from_jwt(token).key
        claims = verify_token(token, tenant, audience, client, key)
    except (jwt.PyJWTError, ValueError, TypeError):
        from .audit import audit
        audit("AUTHENTICATION_FAILED")
        raise HTTPException(401, "Invalid or expired access token",
                            headers={"WWW-Authenticate": "Bearer"}) from None
    app_tenant, allowed, agents = resolve_membership(claims["oid"])
    return Principal(claims["oid"], app_tenant,
                     frozenset(claims["scp"].split()) & allowed,
                     claims["exp"], agents)

def authenticate(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if credentials is None:
        raise HTTPException(401, "Bearer token required",
                            headers={"WWW-Authenticate": "Bearer"})
    return authenticate_token(credentials.credentials)

def refresh_principal(principal: Principal):
    tenant, scopes, agents = resolve_membership(principal.user_id)
    if tenant != principal.tenant_id:
        raise HTTPException(403, "Membership changed")
    refreshed = Principal(principal.user_id, tenant,
                          principal.scopes & scopes, principal.expires_at,
                          principal.agents & agents)
    refreshed.require("AgentFabric.Execute")
    return refreshed
