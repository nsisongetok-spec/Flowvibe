from flowvibe.providers.comfyui import ComfyUIError, ComfyUIProvider


def test_comfyui_graph_wires_standard_nodes():
    graph = ComfyUIProvider._build_graph(
        {"width": 768, "height": 512, "steps": 20, "seed": 42, "negative_prompt": "blur"},
        "A cinematic portrait",
    )
    assert graph["2"]["inputs"]["text"] == "A cinematic portrait"
    assert graph["3"]["inputs"]["text"] == "blur"
    assert graph["4"]["inputs"]["width"] == 768
    assert graph["5"]["inputs"]["steps"] == 20
    assert graph["7"]["inputs"]["images"] == ["6", 0]


def test_comfyui_graph_rejects_invalid_dimensions():
    try:
        ComfyUIProvider._build_graph({"width": 20}, "A prompt")
    except ComfyUIError as exc:
        assert "width" in str(exc)
    else:
        raise AssertionError("Expected invalid width to be rejected")
