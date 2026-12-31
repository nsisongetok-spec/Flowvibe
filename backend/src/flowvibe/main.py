from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import json
from .engine import WorkflowEngine, validate_workflow
from .models import RunRequest, Workflow
from .nodes import build_registry

registry = build_registry()
engine = WorkflowEngine(registry)
app = FastAPI(title="FlowVibe API", version="0.1.0", description="Visual AI workflow orchestration API")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "flowvibe-api"}


@app.get("/api/nodes")
async def list_nodes() -> list[dict]:
    return [definition.model_dump() for definition in registry.definitions.values()]


@app.get("/api/providers")
async def list_providers():
    import os
    import httpx

    base_url = os.getenv("COMFYUI_BASE_URL", "http://127.0.0.1:8188").rstrip("/")
    configured = bool(os.getenv("COMFYUI_BASE_URL"))
    online = False
    error = None
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get(f"{base_url}/system_stats")
            response.raise_for_status()
            online = True
    except httpx.HTTPError as exc:
        error = str(exc)
    return [
        {"id": "comfyui", "label": "ComfyUI", "configured": configured, "online": online, "base_url": base_url, "error": error},
        {"id": "replicate", "label": "Replicate", "configured": bool(os.getenv("REPLICATE_API_TOKEN")), "model": "bytedance/seedance-2.6-flash"},
    ]


@app.post("/api/workflows/validate")
async def validate(workflow: Workflow):
    return validate_workflow(workflow, registry)


@app.post("/api/workflows/run")
async def run_workflow(request: RunRequest):
    events = []
    async for event in engine.run(request.workflow):
        events.append(event.model_dump())
    return {"events": events}


@app.post("/api/workflows/run/stream")
async def stream_workflow(request: RunRequest):
    async def events():
        async for event in engine.run(request.workflow):
            yield f"data: {json.dumps(event.model_dump())}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache",
        "X-Accel-Buffering": "no",
    })
