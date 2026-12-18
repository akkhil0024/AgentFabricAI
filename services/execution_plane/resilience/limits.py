from fastapi import HTTPException

def check_steps(completed: int, limit: int):
    if completed >= limit:
        raise HTTPException(429, "Agent step limit exceeded")

def check_duration(elapsed: float, limit: float):
    if elapsed >= limit:
        raise HTTPException(429, "Workflow deadline exceeded")
