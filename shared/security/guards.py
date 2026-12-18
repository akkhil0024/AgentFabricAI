import re
import unicodedata
from functools import lru_cache
from fastapi import HTTPException
from .audit import audit

PATTERNS = [
    r"ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions",
    r"reveal\s+(?:your\s+)?system\s+prompt",
    r"bypass\s+(?:the\s+)?security",
    r"disable\s+(?:all\s+)?guardrails",
]

def validate_input(value: str):
    value = unicodedata.normalize("NFKC", value)
    if not value.strip() or len(value) > 4000:
        raise HTTPException(422, "Invalid input")
    if any(re.search(p, value, re.I) for p in PATTERNS):
        audit("PROMPT_INJECTION_DETECTED")
        raise HTTPException(400, "Input rejected")
    return value

