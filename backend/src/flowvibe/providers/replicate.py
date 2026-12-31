from __future__ import annotations

import asyncio
import os
import time
from typing import Any

import httpx


class ReplicateError(RuntimeError):
    """Raised when Replicate video generation fails."""


class ReplicateVideoProvider:
    """Replicate adapter for 30-second video with generated synchronized dialogue/audio."""

    model = "bytedance/seedance-2.6-flash"
    api = "https://api.replicate.com/v1"

    def __init__(self, token: str | None = None, timeout: float = 1800) -> None:
        self.token = token or os.getenv("REPLICATE_API_TOKEN", "")
        self.timeout = timeout

    async def generate_video(self, values: dict[str, Any]) -> dict[str, Any]:
        if not self.token:
            raise ReplicateError("Set REPLICATE_API_TOKEN in the backend environment to enable video generation.")
        input_data = self.build_input(values)
        headers = {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json", "Prefer": "wait=60"}
        async with httpx.AsyncClient(timeout=httpx.Timeout(75, connect=15)) as client:
            try:
                response = await client.post(f"{self.api}/models/{self.model}/predictions", headers=headers, json={"input": input_data})
                response.raise_for_status()
                prediction = response.json()
                deadline = time.monotonic() + self.timeout
                while prediction.get("status") not in {"succeeded", "failed", "canceled"}:
                    if time.monotonic() >= deadline:
                        raise ReplicateError(f"Replicate prediction {prediction.get('id', '')} timed out.")
                    get_url = prediction.get("urls", {}).get("get")
                    if not get_url:
                        raise ReplicateError(f"Replicate did not return a prediction polling URL: {prediction}")
                    await asyncio.sleep(3)
                    poll = await client.get(get_url, headers={"Authorization": f"Bearer {self.token}"})
                    poll.raise_for_status()
                    prediction = poll.json()
            except httpx.HTTPStatusError as exc:
                detail = exc.response.text[:1000]
                raise ReplicateError(f"Replicate API returned HTTP {exc.response.status_code}: {detail}") from exc
            except httpx.HTTPError as exc:
                raise ReplicateError(f"Could not reach Replicate: {exc}") from exc

        if prediction.get("status") != "succeeded":
            raise ReplicateError(f"Replicate video generation {prediction.get('status')}: {prediction.get('error') or 'No error detail returned.'}")
        output = prediction.get("output")
        video_url = output if isinstance(output, str) else output[0] if isinstance(output, list) and output else None
        if not isinstance(video_url, str) or not video_url.startswith(("https://", "http://")):
            raise ReplicateError(f"Replicate completed without a usable video URL: {output}")
        return {
            "video_url": video_url,
            "prediction_id": prediction.get("id"),
            "provider": "replicate",
            "model": self.model,
            "duration": input_data["duration"],
        }

    @staticmethod
    def build_input(values: dict[str, Any]) -> dict[str, Any]:
        prompt = str(values.get("prompt", "")).strip()
        if not prompt:
            raise ReplicateError("Video generation needs a non-empty prompt.")
        try:
            duration = int(values.get("duration", 30))
        except (TypeError, ValueError) as exc:
            raise ReplicateError("duration must be an integer between 4 and 30 seconds.") from exc
        if not 4 <= duration <= 30:
            raise ReplicateError("duration must be between 4 and 30 seconds.")
        resolution = str(values.get("resolution", "720p"))
        if resolution not in {"720p", "1080p"}:
            raise ReplicateError("resolution must be 720p or 1080p.")
        aspect_ratio = str(values.get("aspect_ratio", "16:9"))
        if aspect_ratio not in {"16:9", "9:16", "1:1", "4:3", "3:4"}:
            raise ReplicateError("aspect_ratio must be 16:9, 9:16, 1:1, 4:3, or 3:4.")
        return {
            "prompt": prompt,
            "duration": duration,
            "resolution": resolution,
            "aspect_ratio": aspect_ratio,
            "generate_audio": bool(values.get("generate_audio", True)),
            "watermark": bool(values.get("watermark", False)),
            "output_format": "mp4",
        }
