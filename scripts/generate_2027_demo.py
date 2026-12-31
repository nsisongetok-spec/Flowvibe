from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import httpx

MODEL = "bytedance/seedance-2.6-flash"
API = "https://api.replicate.com/v1"
PROMPT = (
    'Create a polished, photorealistic 30-second cinematic talking-head video. '
    'A confident Nigerian man in his early 30s, wearing a tasteful smart-casual outfit, '
    'stands in a modern, welcoming living room with warm natural daylight. Medium close-up, '
    'eye-level camera, realistic skin texture, authentic facial expression, subtle natural '
    'hand gestures, steady camera, shallow depth of field. He looks directly into the lens '
    'and clearly says in a warm, optimistic Nigerian English male voice: '
    '"2027 will be the best year of my life." Keep the delivery sincere, uplifting, and '
    'natural, with accurate synchronized lip movement. Add subtle room ambience only. '
    'No subtitles, no on-screen text, no logos.'
)


def main() -> int:
    token = os.environ.get("REPLICATE_API_TOKEN")
    if not token:
        print("Missing REPLICATE_API_TOKEN secret.", file=sys.stderr)
        return 2

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Prefer": "wait=60",
    }
    payload = {
        "input": {
            "prompt": PROMPT,
            "duration": 30,
            "resolution": "720p",
            "aspect_ratio": "16:9",
            "generate_audio": True,
            "watermark": False,
            "output_format": "mp4",
        }
    }

    with httpx.Client(timeout=httpx.Timeout(75, connect=15)) as client:
        response = client.post(f"{API}/models/{MODEL}/predictions", headers=headers, json=payload)
        response.raise_for_status()
        prediction = response.json()
        deadline = time.monotonic() + 1800

        while prediction.get("status") not in {"succeeded", "failed", "canceled"}:
            if time.monotonic() >= deadline:
                raise TimeoutError("Video generation exceeded the 30-minute job limit.")
            poll_url = prediction.get("urls", {}).get("get")
            if not poll_url:
                raise RuntimeError(f"Replicate did not return a polling URL: {prediction}")
            time.sleep(3)
            poll = client.get(poll_url, headers={"Authorization": f"Bearer {token}"})
            poll.raise_for_status()
            prediction = poll.json()

        if prediction.get("status") != "succeeded":
            raise RuntimeError(f"Replicate generation {prediction.get('status')}: {prediction.get('error')}")

        output = prediction.get("output")
        video_url = output if isinstance(output, str) else output[0] if isinstance(output, list) and output else None
        if not isinstance(video_url, str) or not video_url.startswith(("https://", "http://")):
            raise RuntimeError(f"Replicate returned no valid video URL: {output}")

        video = client.get(video_url, timeout=httpx.Timeout(180, connect=20))
        video.raise_for_status()
        destination = Path("artifacts/flowvibe-2027-demo.mp4")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(video.content)
        print(f"Saved {destination} ({len(video.content)} bytes).")
        print(f"Replicate prediction: {prediction.get('id')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
