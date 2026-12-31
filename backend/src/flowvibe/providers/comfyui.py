from __future__ import annotations

import asyncio
import os
import time
from typing import Any
from urllib.parse import urlencode

import httpx


class ComfyUIError(RuntimeError):
    """Raised when the ComfyUI server rejects or fails a generation."""


class ComfyUIProvider:
    """Minimal ComfyUI HTTP adapter using its public /prompt and /history APIs."""

    def __init__(self, base_url: str | None = None, timeout: float = 900) -> None:
        self.base_url = (base_url or os.getenv("COMFYUI_BASE_URL", "http://127.0.0.1:8188")).rstrip("/")
        self.timeout = timeout

    async def generate_image(self, values: dict[str, Any]) -> dict[str, Any]:
        prompt = str(values.get("prompt", "")).strip()
        if not prompt:
            raise ComfyUIError("Image generation needs a non-empty prompt.")
        graph = self._build_graph(values, prompt)
        async with httpx.AsyncClient(timeout=httpx.Timeout(30, read=30)) as client:
            try:
                response = await client.post(f"{self.base_url}/prompt", json={"prompt": graph})
                response.raise_for_status()
            except httpx.HTTPError as exc:
                raise ComfyUIError(f"Could not submit to ComfyUI at {self.base_url}: {exc}") from exc
            payload = response.json()
            prompt_id = payload.get("prompt_id")
            if not prompt_id:
                raise ComfyUIError(f"ComfyUI did not return a prompt_id: {payload}")

            deadline = time.monotonic() + self.timeout
            while time.monotonic() < deadline:
                await asyncio.sleep(1.0)
                try:
                    history_response = await client.get(f"{self.base_url}/history/{prompt_id}")
                    history_response.raise_for_status()
                    history = history_response.json().get(prompt_id, {})
                except httpx.HTTPError as exc:
                    raise ComfyUIError(f"Could not read ComfyUI job history: {exc}") from exc
                status = history.get("status", {})
                if status.get("status_str") == "error" or status.get("completed") is False and status.get("messages", []) and any(
                    isinstance(message, list) and message and message[0] == "execution_error"
                    for message in status.get("messages", [])
                ):
                    raise ComfyUIError(f"ComfyUI execution failed: {status}")
                outputs = history.get("outputs", {})
                images = []
                for node_output in outputs.values():
                    images.extend(node_output.get("images", []))
                if images:
                    image = images[0]
                    query = urlencode({"filename": image["filename"], "subfolder": image.get("subfolder", ""), "type": image.get("type", "output")})
                    return {
                        "image_url": f"{self.base_url}/view?{query}",
                        "filename": image["filename"],
                        "prompt_id": prompt_id,
                        "provider": "comfyui",
                    }
                if status.get("completed"):
                    raise ComfyUIError("ComfyUI finished but did not return an image output.")
            raise ComfyUIError(f"ComfyUI job {prompt_id} timed out after {self.timeout:g} seconds.")

    @staticmethod
    def _build_graph(values: dict[str, Any], prompt: str) -> dict[str, Any]:
        width = _bounded_int(values.get("width", 1024), 64, 2048, "width")
        height = _bounded_int(values.get("height", 1024), 64, 2048, "height")
        steps = _bounded_int(values.get("steps", 25), 1, 100, "steps")
        cfg = float(values.get("cfg", 7.0))
        if not 0.1 <= cfg <= 30:
            raise ComfyUIError("cfg must be between 0.1 and 30.")
        seed = _bounded_int(values.get("seed", 0), 0, 2**64 - 1, "seed")
        checkpoint = str(values.get("checkpoint") or os.getenv("COMFYUI_CHECKPOINT", "v1-5-pruned-emaonly.safetensors"))
        negative = str(values.get("negative_prompt", ""))
        return {
            "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": checkpoint}},
            "2": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["1", 1]}},
            "3": {"class_type": "CLIPTextEncode", "inputs": {"text": negative, "clip": ["1", 1]}},
            "4": {"class_type": "EmptyLatentImage", "inputs": {"width": width, "height": height, "batch_size": 1}},
            "5": {"class_type": "KSampler", "inputs": {"seed": seed, "steps": steps, "cfg": cfg, "sampler_name": "euler", "scheduler": "normal", "denoise": 1.0, "model": ["1", 0], "positive": ["2", 0], "negative": ["3", 0], "latent_image": ["4", 0]}},
            "6": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["1", 2]}},
            "7": {"class_type": "SaveImage", "inputs": {"filename_prefix": "flowvibe", "images": ["6", 0]}},
        }


def _bounded_int(value: Any, minimum: int, maximum: int, name: str) -> int:
    try:
        result = int(value)
    except (TypeError, ValueError) as exc:
        raise ComfyUIError(f"{name} must be an integer.") from exc
    if not minimum <= result <= maximum:
        raise ComfyUIError(f"{name} must be between {minimum} and {maximum}.")
    return result
