# FlowVibe

FlowVibe is an open-source, ComfyUI-inspired visual workflow studio for composing and running AI media pipelines.

> Early foundation release: the node canvas, workflow schema, validation, DAG executor, and local development stack are being built incrementally. Model execution is deliberately adapter-based; no fake generation results are returned.

## Stack
- Frontend: React, TypeScript, Vite, @xyflow/react, Tailwind CSS
- Backend: Python 3.11+, FastAPI, Pydantic
- Execution: validated JSON DAG, async run events, pluggable node registry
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
- Async execution engine with streamed Server-Sent Events (SSE) progress and dependency-aware in-memory caching
- React Flow canvas with node creation, typed connections, inspector, JSON import/export, and browser-local autosave
- Text utility nodes for exercising the execution engine
- ComfyUI image-generation adapter using the real ComfyUI `/prompt`, `/history`, and `/view` APIs

## Real image generation with ComfyUI
1. Start ComfyUI locally and make sure its HTTP server is reachable (default: `http://127.0.0.1:8188`).
2. Install a checkpoint in ComfyUI's `models/checkpoints` directory.
3. Set `COMFYUI_BASE_URL` and optionally `COMFYUI_CHECKPOINT` in your backend environment. The default checkpoint name is `v1-5-pruned-emaonly.safetensors`.
4. Start the backend and frontend.
5. Add a **Text Prompt** node and a **ComfyUI Image** node, then connect the Text Prompt output to the ComfyUI Image prompt input.
6. Run the workflow. The image node submits a real ComfyUI graph and returns the generated image URL. If ComfyUI is unavailable or the checkpoint is missing, the node reports an error instead of showing a fabricated image.

The ComfyUI adapter currently targets the standard built-in nodes: CheckpointLoaderSimple, CLIPTextEncode, EmptyLatentImage, KSampler, VAEDecode, and SaveImage. A compatible checkpoint must be installed in ComfyUI.

## Workflow files and local autosave
- Use **Export** to download a portable JSON workflow file.
- Use **Import** to restore a previously exported FlowVibe workflow.
- The current canvas is also autosaved in the browser's local storage. This is per-browser/per-device and is not cloud sync; clearing browser site data removes the local copy. Export important workflows for backup or transfer.

## Roadmap
1. Hosted GPU adapters (Modal, RunPod, Replicate)
2. Durable server-side workflow/run persistence and shareable workflow URLs
3. Form Mode and advanced node settings
4. Sandboxed custom-node workers and resource limits
5. Audio/video provider integration, lip-sync, and end-to-end media tests

## Security
Custom nodes are not arbitrary trusted Python plugins. Any future custom-node worker must run in an isolated process/container with resource limits and an explicit allowlist. Do not expose the API publicly without authentication and deployment hardening.

## License
MIT
