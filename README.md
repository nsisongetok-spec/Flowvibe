# FlowVibe

FlowVibe is an open-source, ComfyUI-inspired visual workflow studio for composing and running AI media pipelines.

> Early foundation release: the node canvas, workflow schema, validation, DAG executor, and local development stack are being built incrementally. Model execution is deliberately adapter-based; no fake generation results are returned.

## Stack
- Frontend: React, TypeScript, Vite, @xyflow/react, Tailwind CSS
- Backend: Python 3.11+, FastAPI, Pydantic
- Execution: validated JSON DAG, async run events, pluggable node registry
- Persistence: SQLite (initial local implementation)
- Deployment: Docker Compose

## Quick start

### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -e ".[dev]"
uvicorn flowvibe.main:app --reload
```

API docs: http://localhost:8000/docs

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

## Current capabilities
- Typed workflow and node contracts
- DAG validation (missing nodes, invalid handles, cycles)
- Async execution engine with progress events and dependency-aware in-memory caching
- React Flow canvas with node creation, connections, inspector, and workflow JSON view
- Local mock/text utility nodes for exercising the execution engine; image/video generation requires a configured provider adapter

## Roadmap
1. Local image-generation adapter (ComfyUI HTTP/WebSocket)
2. Hosted GPU adapters (Modal, RunPod, Replicate)
3. Durable workflow/run persistence and shareable workflow URLs
4. Form Mode and advanced node settings
5. Sandboxed custom-node workers and resource limits
6. Audio/video provider integration and end-to-end media tests

## Security
Custom nodes are not arbitrary trusted Python plugins. Any future custom-node worker must run in an isolated process/container with resource limits and an explicit allowlist. Do not expose the API publicly without authentication and deployment hardening.

## License
MIT
