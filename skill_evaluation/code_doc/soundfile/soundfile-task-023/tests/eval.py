import importlib.util
import os
from pathlib import Path

import soundfile as sf

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/workspace")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")
INPUT_PATH = Path("/workspace/input/buffer_seek_target.wav")


def load_module():
    assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"
    spec = importlib.util.spec_from_file_location("agent_output", OUTPUT_FILE)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def round_frame(frame):
    return [round(float(x), 6) for x in frame]


def compute_expected():
    with sf.SoundFile(str(INPUT_PATH), mode="r") as handle:
        first = handle.read(frames=8, dtype="float64", always_2d=True)
        pos_after_first = int(handle.tell())
        handle.seek(-3, 1)
        pos_after_seek = int(handle.tell())
        second = handle.read(frames=5, dtype="float64", always_2d=True)
        pos_after_second = int(handle.tell())
    return {
        "pos_after_first": pos_after_first,
        "pos_after_seek": pos_after_seek,
        "pos_after_second": pos_after_second,
        "first_last_frame": round_frame(first[-1].tolist()),
        "second_first_frame": round_frame(second[0].tolist()),
        "second_shape": [int(second.shape[0]), int(second.shape[1])],
    }


def test_function_exists():
    module = load_module()
    assert hasattr(module, "summarize_seek_overlap")


def test_result_matches_runtime_behavior():
    module = load_module()
    result = module.summarize_seek_overlap(str(INPUT_PATH))
    assert isinstance(result, dict)
    assert result == compute_expected()


def test_source_mentions_seek_and_tell():
    source = Path(OUTPUT_FILE).read_text(encoding="utf-8")
    assert "seek" in source
    assert "tell" in source
    assert "SoundFile" in source
