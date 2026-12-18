from hashlib import sha256
from fastapi import HTTPException

ACQUIRE = """
local tm = redis.call('TIME')
local now = tonumber(tm[1])
for i=1,2 do redis.call('ZREMRANGEBYSCORE', KEYS[i], '-inf', now) end
if redis.call('ZSCORE', KEYS[1], ARGV[1]) then return 1 end
if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[2]) or redis.call('ZCARD', KEYS[2]) >= tonumber(ARGV[3]) then return 0 end
for i=1,2 do redis.call('ZADD', KEYS[i], now+tonumber(ARGV[4]), ARGV[1]) end
return 1
"""
RELEASE = """
for i=1,2 do redis.call('ZREM', KEYS[i], ARGV[1]) end
return 1
"""
def keys(tenant):
    return ["af:admission:{slots}:" + sha256(tenant.encode()).hexdigest(),
            "af:admission:{slots}:global"]

def tenant_limit(tenant_id):
    from shared.database import SessionLocal
    from services.control_plane.tenant_registry.models import Tenant
    with SessionLocal() as db:
        tenant = db.get(Tenant, tenant_id)
        if not tenant or not tenant.enabled:
            raise HTTPException(403, "Tenant unavailable")
        return tenant.max_concurrent_runs

async def acquire(tenant, operation_id):
    import asyncio
    from redis.asyncio import Redis
    from redis.exceptions import RedisError
    from shared.config import get_settings
    settings = get_settings()
    limit = await asyncio.to_thread(tenant_limit, tenant)
    try:
        async with Redis.from_url(settings.redis_url, socket_timeout=3, socket_connect_timeout=3) as redis:
            accepted = await redis.eval(ACQUIRE, 2, *keys(tenant), operation_id,
                min(limit, settings.tenant_defaults.max_concurrent_runs),
                settings.max_global_concurrent_runs, settings.max_workflow_seconds + 120)
    except RedisError:
        raise HTTPException(503, "Admission service unavailable") from None
    if not accepted:
        raise HTTPException(429, "Execution capacity exceeded", headers={"Retry-After":"10"})

async def release(tenant, operation_id):
    from redis.asyncio import Redis
    from shared.config import get_settings
    async with Redis.from_url(get_settings().redis_url, socket_timeout=3, socket_connect_timeout=3) as redis:
        await redis.eval(RELEASE, 2, *keys(tenant), operation_id)
