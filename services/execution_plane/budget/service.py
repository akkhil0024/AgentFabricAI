from datetime import datetime, timezone
from hashlib import sha256
from uuid import uuid4

# Two limits reserved together. Retain uncertain usage conservatively.
RESERVE = """
if redis.call('HEXISTS', KEYS[1], ARGV[1]) == 1 then return 1 end
local tokens = tonumber(redis.call('HGET', KEYS[1], 'tokens') or '0')
local cost = tonumber(redis.call('HGET', KEYS[1], 'cost') or '0')
local workflow = tonumber(redis.call('GET', KEYS[2]) or '0')
if workflow+tonumber(ARGV[2]) > tonumber(ARGV[6]) then return 0 end
if tokens+tonumber(ARGV[2]) > tonumber(ARGV[4]) or cost+tonumber(ARGV[3]) > tonumber(ARGV[5]) then return 0 end
redis.call('INCRBY', KEYS[2], ARGV[2])
redis.call('EXPIRE', KEYS[2], 172800)
redis.call('HINCRBY', KEYS[1], 'tokens', ARGV[2])
redis.call('HINCRBY', KEYS[1], 'cost', ARGV[3])
redis.call('HSET', KEYS[1], ARGV[1], ARGV[2]..':'..ARGV[3])
redis.call('EXPIRE', KEYS[1], 172800)
return 1
"""
SETTLE = """
local value = redis.call('HGET', KEYS[1], ARGV[1])
if not value or value == 'settled' then return 0 end
local t,c = string.match(value, '^(%d+):(%d+)$')
redis.call('HINCRBY', KEYS[1], 'tokens', tonumber(ARGV[2])-tonumber(t))
redis.call('HINCRBY', KEYS[1], 'cost', tonumber(ARGV[3])-tonumber(c))
redis.call('HSET', KEYS[1], ARGV[1], 'settled')
return 1
"""

class Budget:
    def __init__(self, redis, tenant_id, day=None, workflow_id=None):
        day = day or datetime.now(timezone.utc).date().isoformat()
        self.key = "af:budget:{" + sha256(tenant_id.encode()).hexdigest() + "}:" + day
        self.redis = redis
        self.workflow_key = self.key.rsplit(":", 1)[0] + ":workflow:" + (workflow_id or "test")
    def reserve(self, tokens, cost, token_limit, cost_limit, workflow_limit=10**12):
        if min(tokens, cost, token_limit, cost_limit) < 0 or tokens == 0:
            raise ValueError("Invalid budget")
        if max(tokens,cost,token_limit,cost_limit) > 10**12:
            raise ValueError("Budget outside safe integer range")
        reservation = str(uuid4())
        if self.redis.eval(RESERVE, 2, self.key, self.workflow_key, reservation, tokens, cost,
                           token_limit, cost_limit, workflow_limit):
            return reservation
        return None
    def settle(self, reservation, tokens, cost):
        if min(tokens,cost) < 0 or max(tokens,cost) > 10**12:
            raise ValueError("Invalid usage")
        return self.redis.eval(SETTLE, 1, self.key, reservation, tokens, cost)

def estimated_cost(input_tokens, output_tokens, rates):
    # integer micro-USD per token; round rates upward in trusted configuration.
    if any(type(x) is not int or x < 0 for x in (input_tokens, output_tokens, *rates)) or len(rates) != 2:
        raise ValueError("Invalid price")
    return input_tokens*rates[0] + output_tokens*rates[1]
