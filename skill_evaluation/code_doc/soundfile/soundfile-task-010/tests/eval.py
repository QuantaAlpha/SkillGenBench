"""
Test cases for soundfile_task_truncate_at_current_position.

This test file supports both local testing and Docker testing via the TEST_ROOT_DIR
environment variable. By default, it uses /root (Docker mode).

Local testing:
    TEST_ROOT_DIR=/path/to/solution pytest tests/eval.py

Docker testing:
    pytest tests/eval.py
"""

import os
import sys
import shutil
import tempfile
from typing import Any, Dict, List

import numpy as np
import pytest
import soundfile as sf

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/root")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")

assert os.path.exists(OUTPUT_FILE), f"Expected output file not found: {OUTPUT_FILE}"

sys.path.insert(0, ROOT_DIR)
import agent_output  # noqa: E402


class SoundFileSpy:
    """
    Wrap soundfile.SoundFile to record how it is used.
    This helps verify the benchmark's intended API semantics:
    - file opened in read/write mode
    - seek(500)
    - truncate() called without arguments
    - tell() after truncate is 500
    """

    opened_modes: List[str] = []
    seek_calls: List[int] = []
    truncate_args: List[Any] = []
    positions_after_truncate: List[int] = []

    def __init__(self, file, mode="r", *args, **kwargs):
        self._inner = sf._original_SoundFile(file, mode, *args, **kwargs)
        self._mode = mode
        SoundFileSpy.opened_modes.append(mode)

    def seek(self, frames, whence=0):
        SoundFileSpy.seek_calls.append(frames)
        return self._inner.seek(frames, whence)

    def truncate(self, frames=None):
        SoundFileSpy.truncate_args.append(frames)
        result = self._inner.truncate(frames)
        SoundFileSpy.positions_after_truncate.append(self._inner.tell())
        return result

    def tell(self):
        return self._inner.tell()

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def __enter__(self):
        self._inner.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb):
        return self._inner.__exit__(exc_type, exc, tb)

    @classmethod
    def reset(cls):
        cls.opened_modes = []
        cls.seek_calls = []
        cls.truncate_args = []
        cls.positions_after_truncate = []


class TestTruncateAtCurrentPosition:
    def setup_method(self):
        self.test_dir = tempfile.mkdtemp()
        self.test_wav = os.path.join(self.test_dir, "test.wav")

        # Create a deterministic stereo WAV with 1000 frames
        rng = np.random.default_rng(12345)
        data = rng.standard_normal((1000, 2), dtype=np.float32)
        sf.write(self.test_wav, data, 44100)

    def teardown_method(self):
        if hasattr(self, "test_dir") and os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def _patch_soundfile_spy(self, monkeypatch):
        if not hasattr(sf, "_original_SoundFile"):
            sf._original_SoundFile = sf.SoundFile
        SoundFileSpy.reset()
        monkeypatch.setattr(sf, "SoundFile", SoundFileSpy)

        # Also patch inside agent_output in case it imported soundfile as a module
        if hasattr(agent_output, "sf"):
            monkeypatch.setattr(agent_output.sf, "SoundFile", SoundFileSpy, raising=False)

    def test_required_function_exists(self):
        assert hasattr(agent_output, "truncate_at_current_position"), \
            "agent_output.py must define truncate_at_current_position(path)"
        assert callable(agent_output.truncate_at_current_position), \
            "truncate_at_current_position must be callable"

    def test_truncates_in_place_and_returns_expected_dict(self, monkeypatch):
        self._patch_soundfile_spy(monkeypatch)

        result = agent_output.truncate_at_current_position(self.test_wav)

        assert isinstance(result, dict), "Function must return a dictionary"
        for key in [
            "frames_after_truncate",
            "position_after_truncate",
            "frames_after_reopen",
        ]:
            assert key in result, f"Missing required key: {key}"

        assert result["frames_after_truncate"] == 500
        assert result["position_after_truncate"] == 500
        assert result["frames_after_reopen"] == 500

    def test_file_is_opened_in_read_write_mode(self, monkeypatch):
        self._patch_soundfile_spy(monkeypatch)

        agent_output.truncate_at_current_position(self.test_wav)

        assert any(mode in ("r+", "r+b", "rb+") for mode in SoundFileSpy.opened_modes), \
            f"Expected file to be opened in read/write mode, got modes: {SoundFileSpy.opened_modes}"

    def test_seek_to_frame_500(self, monkeypatch):
        self._patch_soundfile_spy(monkeypatch)

        agent_output.truncate_at_current_position(self.test_wav)

        assert 500 in SoundFileSpy.seek_calls, \
            f"Expected seek(500) to be called, got seek calls: {SoundFileSpy.seek_calls}"

    def test_truncate_called_without_arguments(self, monkeypatch):
        self._patch_soundfile_spy(monkeypatch)

        agent_output.truncate_at_current_position(self.test_wav)

        assert SoundFileSpy.truncate_args, "truncate() was never called"
        assert None in SoundFileSpy.truncate_args, \
            f"Expected truncate() to be called without arguments, got: {SoundFileSpy.truncate_args}"

    def test_position_is_500_immediately_after_truncate(self, monkeypatch):
        self._patch_soundfile_spy(monkeypatch)

        agent_output.truncate_at_current_position(self.test_wav)

        assert SoundFileSpy.positions_after_truncate, \
            "No position was recorded after truncate()"
        assert 500 in SoundFileSpy.positions_after_truncate, \
            f"Expected tell() == 500 after truncate(), got: {SoundFileSpy.positions_after_truncate}"

    def test_truncation_persists_after_reopen(self, monkeypatch):
        self._patch_soundfile_spy(monkeypatch)

        agent_output.truncate_at_current_position(self.test_wav)

        with sf._original_SoundFile(self.test_wav, "r") as f:
            assert f.frames == 500, f"Expected 500 frames after reopen, got {f.frames}"
            assert f.tell() == 0, "Fresh reopen should start at position 0"

    def test_file_was_modified_in_place_not_replaced_by_different_path(self, monkeypatch):
        self._patch_soundfile_spy(monkeypatch)

        before_stat = os.stat(self.test_wav)
        result = agent_output.truncate_at_current_position(self.test_wav)
        after_stat = os.stat(self.test_wav)

        assert os.path.exists(self.test_wav), "Original file path must still exist"
        assert result["frames_after_reopen"] == 500
        # inode comparison is not portable everywhere, so keep this lightweight:
        assert before_stat.st_dev == after_stat.st_dev, "File should remain on same device"

    def test_end_to_end_observable_behavior(self, monkeypatch):
        self._patch_soundfile_spy(monkeypatch)

        with sf._original_SoundFile(self.test_wav, "r") as f:
            assert f.frames == 1000, f"Expected initial file to have 1000 frames, got {f.frames}"

        result = agent_output.truncate_at_current_position(self.test_wav)

        with sf._original_SoundFile(self.test_wav, "r") as f:
            persisted_frames = f.frames

        assert result["frames_after_truncate"] == 500
        assert result["position_after_truncate"] == 500
        assert result["frames_after_reopen"] == 500
        assert persisted_frames == 500

    def test_repeated_call_is_stable(self, monkeypatch):
        self._patch_soundfile_spy(monkeypatch)

        r1 = agent_output.truncate_at_current_position(self.test_wav)
        r2 = agent_output.truncate_at_current_position(self.test_wav)

        for r in (r1, r2):
            assert isinstance(r, dict)
            assert r["frames_after_reopen"] == 500

        with sf._original_SoundFile(self.test_wav, "r") as f:
            assert f.frames == 500
