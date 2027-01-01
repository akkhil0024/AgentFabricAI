"""Deterministic least-agency supervisor for scheduled brand tasks."""
import asyncio
import json
import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from shared.security.identity import require_identity, execution_context
from shared.security.guards import validate_input
from shared.security.audit import audit
from .gateway_adapter import invoke_agent
from .schemas import AgentResponse

BrandTask = Literal["research","linkedin","github-medium","networking","conference","analytics"]

class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[a-zA-Z0-9_.:-]{1,100}$")
    classification: Literal["public"]
    text: str = Field(min_length=1,max_length=3000)

class BrandRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task: BrandTask
    sources: list[Evidence] = Field(min_length=1,max_length=10)

async def run_brand_workflow(tenant_id, request_id, request: BrandRequest):
    identity = require_identity(tenant_id,"brand-supervisor","1.0.0")
    message = json.dumps([s.model_dump() for s in request.sources],ensure_ascii=True)
    validate_input(message)
    if re.search(r"sk-or-v1-|ghp_|-----BEGIN .*PRIVATE KEY",message,re.I):
        from fastapi import HTTPException
        raise HTTPException(400,"Suspected secret")
    target = "brand-"+request.task
    child = identity.delegate(target,"1.0.0")
    with execution_context(child):
        audit("AGENT_DELEGATED",resource_id=target,decision="ALLOW")
        response = await asyncio.to_thread(invoke_agent,tenant_id=tenant_id,
            agent_id=target,version="1.0.0",message=message,
            max_tokens=3000 if request.task in ("github-medium","conference") else 1200)
    return AgentResponse(request_id=request_id,delegated_agent=target,
        status="completed",response=response,execution_steps=2)
