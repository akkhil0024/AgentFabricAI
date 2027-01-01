import asyncio,time
from unittest.mock import patch
import pytest
from fastapi import HTTPException
from shared.security.identity import Principal,ExecutionIdentity,execution_context,require_identity
from services.execution_plane.orchestration.brand_workflow import BrandRequest,run_brand_workflow

def test_brand_delegation():
    req=BrandRequest(task="linkedin",sources=[{"id":"s1","classification":"public","text":"Synthetic public evidence"}])
    def invoke(**kw):
        require_identity("tenant","brand-linkedin","1.0.0")
        return "draft"
    for allowed in (True,False):
        agents={"brand-supervisor"} | ({"brand-linkedin"} if allowed else set())
        p=Principal("user","tenant",frozenset({"AgentFabric.Execute"}),int(time.time())+60,frozenset(agents))
        with execution_context(ExecutionIdentity(p,"brand-supervisor","1.0.0","run")),patch("services.execution_plane.orchestration.brand_workflow.invoke_agent",side_effect=invoke),patch("services.execution_plane.orchestration.brand_workflow.audit"):
            if allowed:
                assert asyncio.run(run_brand_workflow("tenant","run",req)).response=="draft"
            else:
                with pytest.raises(HTTPException): asyncio.run(run_brand_workflow("tenant","run",req))
