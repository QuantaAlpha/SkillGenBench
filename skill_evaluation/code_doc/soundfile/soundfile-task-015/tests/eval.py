"""
Test cases for soundfile task: get format_info and subtype_info descriptions

This test file supports both local testing and Docker testing via the TEST_ROOT_DIR
environment variable. By default, it uses /root (Docker mode).

Local testing:
    TEST_ROOT_DIR=/path/to/solution pytest tests/eval.py

Docker testing:
    pytest tests/eval.py
"""

import os
import sys
import inspect
import tempfile

import numpy as np
import pytest
import soundfile as sf

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/root")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")

sys.path.insert(0, ROOT_DIR)
import agent_output


def get_target_function():
    assert os.path.exists(OUTPUT_FILE), "agent_output.py does not exist"

    assert hasattr(agent_output, "inspect_wav_descriptions"), (
        "agent_output.py must define inspect_wav_descriptions(path: str)"
    )
    func = agent_output.inspect_wav_descriptions
    assert callable(func), "inspect_wav_descriptions must be callable"
    return func


def create_pcm24_wav(path: str):
    """Create a small valid WAV file with PCM_24 subtype."""
    data = np.array(
        [0.0, 0.1, -0.1, 0.25, -0.25, 0.5, -0.5, 0.0],
        dtype=np.float32,
    )
    sf.write(path, data, samplerate=16000, format="WAV", subtype="PCM_24")


class TestAPIContract:
    def test_required_function_exists(self):
        func = get_target_function()
        sig = inspect.signature(func)
        params = list(sig.parameters.values())

        assert len(params) == 1, "inspect_wav_descriptions must take exactly one argument: path"
        assert params[0].name == "path", "Function argument should be named 'path'"

    def test_returns_required_dict_shape(self):
        func = get_target_function()

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            wav_path = tmp.name

        try:
            create_pcm24_wav(wav_path)
            result = func(wav_path)

            assert isinstance(result, dict), "Function must return a dictionary"

            expected_keys = {
                "format_code",
                "subtype_code",
                "format_info",
                "subtype_info",
            }
            assert set(result.keys()) == expected_keys, (
                f"Returned dict must contain exactly these keys: {expected_keys}"
            )

            for key in expected_keys:
                assert isinstance(result[key], str), f"{key} must be a string"
                assert result[key], f"{key} must not be empty"
        finally:
            if os.path.exists(wav_path):
                os.unlink(wav_path)


class TestBehaviorWithRealFile:
    def test_matches_reference_properties(self):
        func = get_target_function()

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            wav_path = tmp.name

        try:
            create_pcm24_wav(wav_path)

            result = func(wav_path)

            with sf.SoundFile(wav_path) as f:
                expected = {
                    "format_code": f.format,
                    "subtype_code": f.subtype,
                    "format_info": f.format_info,
                    "subtype_info": f.subtype_info,
                }

            assert result == expected, (
                "Returned values must exactly match the properties from soundfile.SoundFile"
            )
        finally:
            if os.path.exists(wav_path):
                os.unlink(wav_path)

    def test_descriptions_are_not_codes(self):
        func = get_target_function()

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            wav_path = tmp.name

        try:
            create_pcm24_wav(wav_path)

            result = func(wav_path)

            assert result["format_code"] == "WAV", "Expected WAV format code for test file"
            assert result["subtype_code"] == "PCM_24", "Expected PCM_24 subtype code for test file"

            assert result["format_info"] != result["format_code"], (
                "format_info must be a human-readable description, not the format code"
            )
            assert result["subtype_info"] != result["subtype_code"], (
                "subtype_info must be a human-readable description, not the subtype code"
            )

            # Additional sanity checks to distinguish description from code
            assert (
                "(" in result["format_info"]
                or " " in result["format_info"]
                or len(result["format_info"]) > len(result["format_code"])
            ), f"format_info does not look like a human-readable description: {result['format_info']}"

            assert (
                " " in result["subtype_info"]
                or len(result["subtype_info"]) > len(result["subtype_code"])
            ), f"subtype_info does not look like a human-readable description: {result['subtype_info']}"
        finally:
            if os.path.exists(wav_path):
                os.unlink(wav_path)


class TestUsesRuntimeProperties:
    def test_reads_properties_from_soundfile_object_not_hardcoded(self, monkeypatch):
        func = get_target_function()

        access_log = []

        class FakeSoundFile:
            def __init__(self, path, *args, **kwargs):
                self.path = path

            def __enter__(self):
                access_log.append(("enter", self.path))
                return self

            def __exit__(self, exc_type, exc, tb):
                access_log.append(("exit", self.path))
                return False

            @property
            def format(self):
                access_log.append("format")
                return "WAV"

            @property
            def subtype(self):
                access_log.append("subtype")
                return "PCM_24"

            @property
            def format_info(self):
                access_log.append("format_info")
                return "FAKE HUMAN WAV DESCRIPTION"

            @property
            def subtype_info(self):
                access_log.append("subtype_info")
                return "FAKE HUMAN PCM DESCRIPTION"

        # Patch common import styles
        monkeypatch.setattr(sf, "SoundFile", FakeSoundFile)

        if hasattr(agent_output, "sf"):
            monkeypatch.setattr(agent_output.sf, "SoundFile", FakeSoundFile, raising=False)
        if hasattr(agent_output, "soundfile"):
            monkeypatch.setattr(agent_output.soundfile, "SoundFile", FakeSoundFile, raising=False)
        if hasattr(agent_output, "SoundFile"):
            monkeypatch.setattr(agent_output, "SoundFile", FakeSoundFile, raising=False)

        result = func("dummy.wav")

        assert result["format_code"] == "WAV"
        assert result["subtype_code"] == "PCM_24"
        assert result["format_info"] == "FAKE HUMAN WAV DESCRIPTION"
        assert result["subtype_info"] == "FAKE HUMAN PCM DESCRIPTION"

        assert "format" in access_log, "Function must access the format property"
        assert "subtype" in access_log, "Function must access the subtype property"
        assert "format_info" in access_log, "Function must access the format_info property"
        assert "subtype_info" in access_log, "Function must access the subtype_info property"


class TestSourceQuality:
    def test_solution_mentions_soundfile_usage(self):
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            source = f.read()

        assert "SoundFile" in source or "soundfile" in source or "sf." in source, (
            "Solution should use the soundfile library to inspect the file"
        )