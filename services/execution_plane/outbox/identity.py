import json
from hashlib import sha256

def event_id(tenant, operation, event_type):
    return sha256(json.dumps([tenant, operation, event_type], separators=(",", ":")).encode()).hexdigest()
