from typing import Any
from .engine import NodeRegistry
from .models import NodeDefinition, Port
from .providers.comfyui import ComfyUIProvider
from .providers.replicate import ReplicateVideoProvider


def build_registry() -> NodeRegistry:
    registry = NodeRegistry()
    registry.definitions = {
        "text.prompt": NodeDefinition(type="text.prompt", label="Text Prompt", category="Input", outputs=[Port(id="text", label="Text", data_type="text")]),
        "text.uppercase": NodeDefinition(type="text.uppercase", label="Uppercase", category="Text", inputs=[Port(id="text", label="Text", data_type="text")], outputs=[Port(id="text", label="Text", data_type="text")]),
        "text.preview": NodeDefinition(type="text.preview", label="Text Preview", category="Output", inputs=[Port(id="text", label="Text", data_type="text")]),
        "image.comfyui": NodeDefinition(type="image.comfyui", label="ComfyUI Image", category="Generation", inputs=[Port(id="prompt", label="Prompt", data_type="text"), Port(id="negative_prompt", label="Negative prompt", data_type="text")], outputs=[Port(id="image", label="Image", data_type="image")]),
        "video.replicate": NodeDefinition(type="video.replicate", label="Replicate Video", category="Generation", inputs=[Port(id="prompt", label="Prompt", data_type="text")], outputs=[Port(id="video", label="Video", data_type="video")]),
    }

    async def prompt(data: dict[str, Any], _: dict[str, Any]) -> dict[str, Any]:
        return {"text": str(data.get("prompt", "Hello from FlowVibe"))}

    async def uppercase(data: dict[str, Any], _: dict[str, Any]) -> dict[str, Any]:
        return {"text": str(data.get("text", "")).upper()}

    async def preview(data: dict[str, Any], _: dict[str, Any]) -> dict[str, Any]:
        return {"text": str(data.get("text", ""))}

    registry.register("text.prompt", prompt)
    registry.register("text.uppercase", uppercase)
    registry.register("text.preview", preview)

    comfyui = ComfyUIProvider()

    async def generate_image(data: dict[str, Any], _: dict[str, Any]) -> dict[str, Any]:
        return await comfyui.generate_image(data)

    registry.register("image.comfyui", generate_image)

    replicate = ReplicateVideoProvider()

    async def generate_video(data: dict[str, Any], _: dict[str, Any]) -> dict[str, Any]:
        return await replicate.generate_video(data)

    registry.register("video.replicate", generate_video)
    return registry
