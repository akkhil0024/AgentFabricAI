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

@lru_cache(maxsize=1)
def engines():
    from presidio_analyzer import AnalyzerEngine
    from presidio_anonymizer import AnonymizerEngine
    return AnalyzerEngine(), AnonymizerEngine()

def sanitize(value: str):
    try:
        from presidio_anonymizer.entities import OperatorConfig
        analyzer, anonymizer = engines()
        results = analyzer.analyze(text=value, language="en",
            entities=["EMAIL_ADDRESS", "PHONE_NUMBER", "PERSON", "CREDIT_CARD", "US_SSN"])
        if results:
            audit("PII_REDACTED")
        return anonymizer.anonymize(text=value, analyzer_results=results,
            operators={"DEFAULT": OperatorConfig("replace", {"new_value": "[REDACTED]"})}).text
    except Exception:
        audit("PII_GUARD_UNAVAILABLE")
        raise HTTPException(503, "Data protection unavailable") from None
