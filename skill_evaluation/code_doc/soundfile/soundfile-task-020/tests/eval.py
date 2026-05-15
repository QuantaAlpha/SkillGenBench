"""
Test cases for soundfile_task_seekability_requirements

This test file supports both local testing and Docker testing via TEST_ROOT_DIR.
By default, it uses /root (Docker mode).

Local testing:
    TEST_ROOT_DIR=/path/to/solution pytest tests/eval.py

Docker testing:
    pytest tests/eval.py
"""

import os
import sys
import io
import inspect
import importlib.util

import pytest
import soundfile as sf

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/root")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")


def _load_agent_output():
    assert os.path.exists(OUTPUT_FILE), f"Expected file not found: {OUTPUT_FILE}"
    spec = importlib.util.spec_from_file_location("agent_output", OUTPUT_FILE)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


agent_output = _load_agent_output()


def _get_result():
    assert hasattr(agent_output, "main"), "agent_output.py must define a main() function"
    result = agent_output.main()
    assert isinstance(result, dict), "main() must return a dictionary"
    return result


class TestStructure:
    def test_output_file_exists(self):
        assert os.path.exists(OUTPUT_FILE), "agent_output.py must exist"

    def test_main_exists(self):
        assert hasattr(agent_output, "main"), "agent_output.py must define main()"

    def test_main_returns_dict(self):
        result = _get_result()
        assert isinstance(result, dict), "main() must return a dictionary"

    def test_required_keys_exist(self):
        result = _get_result()
        required_keys = {
            "open_failed_without_seek_tell",
            "open_exception_type",
            "open_exception_message",
            "source_confirms_seek_tell_required",
            "source_confirms_start_requires_seekable",
            "source_confirms_frames_required_for_non_seekable",
            "documentation",
        }
        missing = required_keys - set(result.keys())
        assert not missing, f"Missing required keys: {sorted(missing)}"


class TestBehavioralValidation:
    def test_solution_imports_soundfile(self):
        source = inspect.getsource(agent_output)
        assert "soundfile" in source.lower(), "Solution must import and use soundfile"

    def test_custom_object_is_non_seekable_by_interface(self):
        # Encourage an actual custom object, but don't hardcode the exact class name
        cls_candidates = [
            getattr(agent_output, name)
            for name in dir(agent_output)
            if "seek" in name.lower() or "file" in name.lower() or "io" in name.lower()
        ]

        # The solution may or may not expose the class publicly; if not, this test does not fail here.
        if cls_candidates:
            instantiated = False
            for candidate in cls_candidates:
                if isinstance(candidate, type):
                    try:
                        obj = candidate()
                    except Exception:
                        continue
                    instantiated = True
                    # It should be file-like for bytes
                    assert hasattr(obj, "write"), "Custom file-like object should have write()"
                    assert hasattr(obj, "read") or hasattr(obj, "readinto"), \
                        "Custom file-like object should have read() or readinto()"
                    # The key point: no seek/tell support
                    assert not hasattr(obj, "seek"), "Custom object should intentionally omit seek()"
                    assert not hasattr(obj, "tell"), "Custom object should intentionally omit tell()"
                    break
            if not instantiated:
                pytest.skip("No public instantiable custom file-like class exposed; behavior is tested elsewhere.")

    def test_opening_non_seekable_python_file_like_fails(self):
        """
        Ground-truth check against soundfile itself:
        a Python file-like object without seek/tell should be rejected.
        """
        class MinimalNonSeekable(io.BytesIO):
            def seek(self, *args, **kwargs):
                raise AttributeError("seek not supported")

            def tell(self, *args, **kwargs):
                raise AttributeError("tell not supported")

        # Remove attributes at the instance level is not enough for hasattr(class instance).
        # So build a pure wrapper that truly omits them.
        class Wrapper:
            def __init__(self):
                self._buf = io.BytesIO()

            def write(self, b):
                return self._buf.write(b)

            def read(self, n=-1):
                return self._buf.read(n)

        obj = Wrapper()
        assert hasattr(obj, "write")
        assert hasattr(obj, "read")
        assert not hasattr(obj, "seek")
        assert not hasattr(obj, "tell")

        with pytest.raises(Exception) as excinfo:
            sf.SoundFile(
                obj,
                mode="w",
                samplerate=16000,
                channels=1,
                format="WAV",
                subtype="PCM_16",
            )

        # soundfile should reject this object at open time
        assert isinstance(excinfo.value, TypeError) or isinstance(excinfo.value, sf.SoundFileError), \
            f"Unexpected exception type: {type(excinfo.value).__name__}: {excinfo.value}"

    def test_agent_reports_open_failure_correctly(self):
        result = _get_result()

        assert result["open_failed_without_seek_tell"] is True, \
            "open_failed_without_seek_tell must be True"

        exc_type = str(result["open_exception_type"])
        exc_msg = str(result["open_exception_message"])

        assert exc_type, "open_exception_type must be non-empty"
        assert exc_msg, "open_exception_message must be non-empty"

        # We allow slight variation across soundfile versions, but it must clearly indicate rejection
        lowered = f"{exc_type} {exc_msg}".lower()
        assert any(token in lowered for token in ["typeerror", "soundfile", "invalid file", "error opening"]), \
            f"Reported exception does not look like a real soundfile open failure: {exc_type}: {exc_msg}"


class TestSourceBackedFacts:
    def test_ground_truth_from_installed_soundfile_source(self):
        source = inspect.getsource(sf)

        # file-like object requirements
        assert "hasattr(file, 'seek')" in source
        assert "hasattr(file, 'tell')" in source

        # non-seekable restrictions
        assert "start is only allowed for seekable files" in source
        assert "frames must be specified for non-seekable files" in source

    def test_agent_confirms_source_facts(self):
        result = _get_result()

        assert result["source_confirms_seek_tell_required"] is True, \
            "Must confirm from source/docs that seek() and tell() are required for Python file-like objects"

        assert result["source_confirms_start_requires_seekable"] is True, \
            "Must confirm from source/docs that non-zero start requires a seekable file"

        assert result["source_confirms_frames_required_for_non_seekable"] is True, \
            "Must confirm from source/docs that non-seekable reads require an explicit frame count"

    def test_documentation_quality(self):
        result = _get_result()
        doc = str(result["documentation"]).lower()

        assert "seek" in doc and "tell" in doc, \
            "Documentation must mention seek/tell requirements"

        assert "start" in doc and "seekable" in doc, \
            "Documentation must mention that start requires seekability"

        assert "frames" in doc and "non-seekable" in doc, \
            "Documentation must mention frame-count restriction for non-seekable files"

        assert (
            "start is only allowed for seekable files" in doc
            or "frames must be specified for non-seekable files" in doc
        ), "documentation should include at least one exact restriction string from soundfile source"


class TestAntiCheatSignals:
    def test_not_just_hardcoded_empty_payload(self):
        result = _get_result()

        # Basic sanity: documentation should be meaningfully descriptive
        assert len(str(result["documentation"]).strip()) >= 80, \
            "documentation is too short to be a meaningful explanation"

    def test_solution_contains_runtime_open_attempt(self):
        source = inspect.getsource(agent_output).lower()
        assert "soundfile(" in source or "sf.soundfile(" in source, \
            "Solution should actually attempt to open with soundfile.SoundFile"

    def test_solution_uses_source_or_introspection(self):
        source = inspect.getsource(agent_output).lower()
        assert (
            "inspect.getsource" in source
            or "start is only allowed for seekable files" in source
            or "frames must be specified for non-seekable files" in source
        ), "Solution should ground the documentation in actual soundfile source/docs"
