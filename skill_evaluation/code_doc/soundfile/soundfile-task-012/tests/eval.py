import os
import sys
import tempfile
import importlib
from unittest.mock import patch

import numpy as np
import pytest
import soundfile as sf

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/root")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")


def load_agent_module():
    if ROOT_DIR not in sys.path:
        sys.path.insert(0, ROOT_DIR)
    if "agent_output" in sys.modules:
        del sys.modules["agent_output"]
    return importlib.import_module("agent_output")


def write_test_wav(data, samplerate=16000):
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp.close()
    # Use FLOAT subtype to minimize codec-induced differences
    sf.write(tmp.name, data, samplerate, subtype="FLOAT")
    return tmp.name


@pytest.fixture(params=["mono", "stereo"])
def test_audio_file(request):
    """
    Create audio with deterministic, frame-unique content.
    Parametrized over mono and stereo to catch frame/sample confusion.
    """
    sr = 16000
    n_frames = 4000

    # Deterministic signal with nontrivial local structure
    t = np.arange(n_frames, dtype=np.float32)
    base = (
        0.25 * np.sin(2 * np.pi * t / 37.0)
        + 0.10 * np.cos(2 * np.pi * t / 83.0)
        + (t / n_frames) * 0.05
    ).astype(np.float32)

    if request.param == "mono":
        data = base
    else:
        ch2 = (
            0.30 * np.cos(2 * np.pi * t / 53.0)
            - 0.08 * np.sin(2 * np.pi * t / 29.0)
            + (t / n_frames) * 0.02
        ).astype(np.float32)
        data = np.stack([base, ch2], axis=1)

    path = write_test_wav(data, samplerate=sr)
    yield path, data, sr
    os.unlink(path)


class TestAudioSegmentExtraction:
    def test_output_file_exists(self):
        assert os.path.exists(OUTPUT_FILE), "agent_output.py must exist"

    def test_function_exists(self):
        agent_output = load_agent_module()
        assert hasattr(agent_output, "read_audio_segment"), \
            "agent_output.py must define read_audio_segment(filename)"

    def test_returns_tuple_of_data_and_samplerate(self, test_audio_file):
        path, _, sr = test_audio_file
        agent_output = load_agent_module()

        result = agent_output.read_audio_segment(path)
        assert isinstance(result, tuple), "Function must return a tuple (data, samplerate)"
        assert len(result) == 2, "Function must return exactly two values: (data, samplerate)"

        data, returned_sr = result
        assert isinstance(data, np.ndarray), "Returned audio data must be a numpy array"
        assert isinstance(returned_sr, int), "Returned samplerate must be an int"
        assert returned_sr == sr, "Returned samplerate is incorrect"

    def test_exact_region_is_returned(self, test_audio_file):
        path, full_data, sr = test_audio_file
        agent_output = load_agent_module()

        segment, returned_sr = agent_output.read_audio_segment(path)
        expected = full_data[1000:1500]

        assert returned_sr == sr, "Sample rate mismatch"
        assert segment.shape == expected.shape, \
            f"Expected shape {expected.shape}, got {segment.shape}"
        assert np.allclose(segment, expected, rtol=1e-6, atol=1e-7), \
            "Returned segment does not match frames 1000:1500"

    def test_returns_exactly_500_frames_for_mono_or_stereo(self, test_audio_file):
        path, full_data, _ = test_audio_file
        agent_output = load_agent_module()

        segment, _ = agent_output.read_audio_segment(path)

        assert segment.shape[0] == 500, \
            f"Expected exactly 500 frames, got {segment.shape[0]}"

        if full_data.ndim == 1:
            assert segment.ndim == 1, "Mono input should return 1D array"
        else:
            assert segment.ndim == 2, "Multi-channel input should return 2D array"
            assert segment.shape[1] == full_data.shape[1], \
                "Channel count must be preserved"

    def test_uses_soundfile_read_with_start_stop(self, test_audio_file):
        path, _, _ = test_audio_file
        agent_output = load_agent_module()

        original_read = sf.read
        captured_calls = []

        def spy_read(*args, **kwargs):
            captured_calls.append((args, kwargs))
            return original_read(*args, **kwargs)

        with patch("soundfile.read", side_effect=spy_read):
            segment, sr = agent_output.read_audio_segment(path)

        assert captured_calls, "Implementation must call soundfile.read()"

        range_calls = []
        for args, kwargs in captured_calls:
            if len(args) >= 1 and args[0] == path:
                if kwargs.get("start", None) == 1000 and kwargs.get("stop", None) == 1500:
                    range_calls.append((args, kwargs))

        assert range_calls, \
            "read_audio_segment() must call soundfile.read(filename, start=1000, stop=1500)"

        # The extraction call must not use frames= together with stop= path
        for _, kwargs in range_calls:
            assert "frames" not in kwargs, \
                "Range-based extraction should use start/stop, not frames"

    def test_no_full_file_read_inside_extraction_path(self, test_audio_file):
        path, _, _ = test_audio_file
        agent_output = load_agent_module()

        original_read = sf.read
        captured_calls = []

        def spy_read(*args, **kwargs):
            captured_calls.append((args, kwargs))
            return original_read(*args, **kwargs)

        with patch("soundfile.read", side_effect=spy_read):
            agent_output.read_audio_segment(path)

        calls_for_target_file = [
            (args, kwargs)
            for args, kwargs in captured_calls
            if len(args) >= 1 and args[0] == path
        ]

        assert calls_for_target_file, "Expected at least one soundfile.read() call"

        # Disallow full read of the same file during the extraction path
        full_reads = []
        for args, kwargs in calls_for_target_file:
            has_start = "start" in kwargs
            has_stop = "stop" in kwargs
            if not has_start and not has_stop:
                full_reads.append((args, kwargs))

        assert not full_reads, \
            "read_audio_segment() must not load the whole file and slice afterward"

    def test_does_not_use_soundfile_class_api(self):
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            code = f.read()

        forbidden_patterns = [
            "SoundFile(",
            "sf.SoundFile(",
            "soundfile.SoundFile(",
            ".seek(",
        ]
        for pattern in forbidden_patterns:
            assert pattern not in code, \
                f"Implementation must not rely on SoundFile class API: found '{pattern}'"