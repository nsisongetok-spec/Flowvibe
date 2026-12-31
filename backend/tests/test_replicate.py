from flowvibe.providers.replicate import ReplicateError, ReplicateVideoProvider


def test_seedance_input_defaults_to_thirty_seconds_with_audio():
    payload = ReplicateVideoProvider.build_input({"prompt": 'A Nigerian man says: "2027 will be the best year of my life."'})

    assert payload["duration"] == 30
    assert payload["resolution"] == "720p"
    assert payload["aspect_ratio"] == "16:9"
    assert payload["generate_audio"] is True
    assert payload["output_format"] == "mp4"


def test_seedance_rejects_duration_over_thirty_seconds():
    try:
        ReplicateVideoProvider.build_input({"prompt": "A speaking person", "duration": 31})
    except ReplicateError as exc:
        assert "4 and 30" in str(exc)
    else:
        raise AssertionError("Expected duration validation to fail")


def test_seedance_requires_a_prompt():
    try:
        ReplicateVideoProvider.build_input({"prompt": "  "})
    except ReplicateError as exc:
        assert "non-empty prompt" in str(exc)
    else:
        raise AssertionError("Expected empty prompt validation to fail")
