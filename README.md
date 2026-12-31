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
- Replicate Seedance 2.6 Flash video node for 4–30 second MP4 generation with native synchronized dialogue/audio

## Real image generation with ComfyUI
1. Start ComfyUI locally and make sure its HTTP server is reachable (default: `http://127.0.0.1:8188`).
2. Install a checkpoint in ComfyUI's `models/checkpoints` directory.
3. Set `COMFYUI_BASE_URL` and optionally `COMFYUI_CHECKPOINT` in your backend environment. The default checkpoint name is `v1-5-pruned-emaonly.safetensors`.
4. Start the backend and frontend.
5. Add a **Text Prompt** node and a **ComfyUI Image** node, then connect the Text Prompt output to the ComfyUI Image prompt input.
6. Run the workflow. The image node submits a real ComfyUI graph and returns the generated image URL. If ComfyUI is unavailable or the checkpoint is missing, the node reports an error instead of showing a fabricated image.

The ComfyUI adapter currently targets the standard built-in nodes: CheckpointLoaderSimple, CLIPTextEncode, EmptyLatentImage, KSampler, VAEDecode, and SaveImage. A compatible checkpoint must be installed in ComfyUI.

## Real video generation with Replicate
1. Create a Replicate account and generate an API token.
2. Set `REPLICATE_API_TOKEN` in the backend environment. Keep this token on the server; never put it in frontend variables or commit it to Git.
3. Restart the backend. The provider status endpoint reports whether the token is configured.
4. Import the ready-made [2027 demo workflow](examples/2027-best-year-demo.json), or add a **Text Prompt** node and a **Replicate Video** node and connect them.
5. Run the workflow. FlowVibe submits a real prediction to `bytedance/seedance-2.6-flash`, waits for completion, and displays the returned MP4 in the video node. The node defaults to 30 seconds, 720p, 16:9, with synchronized generated audio enabled.

Seedance 2.6 Flash supports 4–30 second clips and dialogue in quoted text, with generated lip movement and audio. Generation is a paid Replicate API operation; check the current model pricing before running. If the token is missing or the provider fails, FlowVibe reports the error rather than displaying a placeholder video.

## Generate and retrieve the 2027 demo MP4
The repository includes a manual GitHub Actions job that generates the actual 30-second video and uploads it as an artifact—no mock video is used.

1. In GitHub, open **Settings → Secrets and variables → Actions → New repository secret**.
2. Name the secret `REPLICATE_API_TOKEN` and paste your Replicate API token. Do not paste the token into chat, source code, or a committed `.env` file.
3. Open **Actions → Generate 2027 Demo Video → Run workflow**.
4. When the run succeeds, open the run summary and download the `flowvibe-2027-demo-video` artifact. It contains `flowvibe-2027-demo.mp4`.

This run uses paid Replicate generation. It requests a 30-second, 720p, 16:9 clip with generated speech/audio and dialogue lip-sync. You control whether to start the paid run by manually triggering the workflow.

## Workflow files and local autosave
- Use **Export** to download a portable JSON workflow file.
- Use **Import** to restore a previously exported FlowVibe workflow.
- The current canvas is also autosaved in the browser's local storage. This is per-browser/per-device and is not cloud sync; clearing browser site data removes the local copy. Export important workflows for backup or transfer.

## Roadmap
1. Durable server-side workflow/run persistence and shareable workflow URLs
2. Form Mode and advanced node settings
3. Sandboxed custom-node workers and resource limits
4. Additional hosted GPU providers and media nodes

## Security
Custom nodes are not arbitrary trusted Python plugins. Any future custom-node worker must run in an isolated process/container with resource limits and an explicit allowlist. Do not expose the API publicly without authentication and deployment hardening.

## License
MIT
