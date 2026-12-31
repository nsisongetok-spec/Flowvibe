from typing import Any
from .engine import NodeRegistry
from .models import NodeDefinition, Port


def build_registry() -> NodeRegistry:
    registry = NodeRegistry()
    registry.definitions = {
        "text.prompt": NodeDefinition(type="text.prompt", label="Text Prompt", category="Input", outputs=[Port(id="text", label="Text", data_type="text")]),
        "text.uppercase": NodeDefinition(type="text.uppercase", label="Uppercase", category="Text", inputs=[Port(id="text", label="Text", data_type="text")], outputs=[Port(id="text", label="Text", data_type="text")]),
        "text.preview": NodeDefinition(type="text.preview", label="Text Preview", category="Output", inputs=[Port(id="text", label="Text", data_type="text")]),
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
    return registry
