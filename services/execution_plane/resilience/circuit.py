from hashlib import sha256

FAIL = """
local failures = redis.call('INCR', KEYS[1])
if failures == 1 then redis.call('EXPIRE', KEYS[1], ARGV[2]) end
if failures >= tonumber(ARGV[1]) then
    redis.call('SET', KEYS[2], '1', 'EX', ARGV[2])
end
return failures
"""

class Circuit:
    def __init__(self, redis, model_id, threshold=5, cooldown=30):
        prefix = "af:circuit:{" + sha256(model_id.encode()).hexdigest() + "}"
        self.failures, self.open_key = prefix+":fails", prefix+":open"
        self.redis, self.threshold, self.cooldown = redis, threshold, cooldown
    def available(self):
        return not self.redis.exists(self.open_key)
    def failed(self):
        return self.redis.eval(FAIL, 2, self.failures, self.open_key, self.threshold, self.cooldown)
    def succeeded(self):
        # Do not prematurely close an already open circuit due to an older in-flight request.
        if self.available():
            self.redis.delete(self.failures)

def model_candidates(primary, configured):
    return list(dict.fromkeys([primary, *configured.get(primary, [])]))
