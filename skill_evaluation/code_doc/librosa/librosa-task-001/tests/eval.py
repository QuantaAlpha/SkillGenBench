import importlib.util
import os
from pathlib import Path

import librosa
import numpy as np

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/workspace")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")
INPUT_PATH = Path("/workspace/input/feature_sequence.npy")


def load_module():
    assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"
    spec = importlib.util.spec_from_file_location("agent_output", OUTPUT_FILE)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def round_list(values):
    return [round(float(x), 6) for x in values]


def compute_expected():
    data = np.load(INPUT_PATH)
    stacked = librosa.feature.stack_memory(data, n_steps=3, delay=-1)
    block_offset = int(data.shape[0])
    return {
        "input_shape": [int(data.shape[0]), int(data.shape[1])],
        "stacked_shape": [int(stacked.shape[0]), int(stacked.shape[1])],
        "row0_head": round_list(stacked[0, :6].tolist()),
        "future_block_head": round_list(stacked[block_offset, :6].tolist()),
    }


def test_function_exists():
    module = load_module()
    assert hasattr(module, "summarize_future_stack")


def test_result_matches_runtime_behavior():
    module = load_module()
    result = module.summarize_future_stack(str(INPUT_PATH))
    assert isinstance(result, dict)
    assert result == compute_expected()


def test_source_mentions_stack_memory_and_negative_delay():
    source = Path(OUTPUT_FILE).read_text(encoding="utf-8")
    assert "stack_memory" in source
    assert "delay=-1" in source or "delay = -1" in source
