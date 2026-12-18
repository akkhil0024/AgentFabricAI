"""One retry owner (Temporal); provider errors deliberately classified narrowly."""
def transient_status(status):
    return status in (408, 429, 500, 502, 503, 504)

def activity_retryable(status, detail):
    return status == 502 and detail == "Transient model provider failure"
