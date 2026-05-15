import importlib.util
import os
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/workspace")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")
INPUT_PATH = Path("/workspace/input/float_42_6.wav")


def load_module():
    assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"
    spec = importlib.util.spec_from_file_location("agent_output", OUTPUT_FILE)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def compute_expected():
    data, samplerate = sf.read(str(INPUT_PATH), dtype="int32")
    flat = np.asarray(data).reshape(-1)
    shape = list(data.shape) if getattr(data, 'ndim', 1) > 1 else [int(len(data))]
    return {
        "shape": [int(x) for x in shape],
        "samplerate": int(samplerate),
        "first_values": [int(x) for x in flat[:8].tolist()],
        "min": int(flat.min()),
        "max": int(flat.max()),
    }


def test_function_exists():
    module = load_module()
    assert hasattr(module, "read_float_as_int32")


def test_result_matches_runtime_behavior():
    module = load_module()
    result = module.read_float_as_int32(str(INPUT_PATH))
    assert isinstance(result, dict)
    assert result == compute_expected()


def test_source_mentions_dtype_int32():
    source = Path(OUTPUT_FILE).read_text(encoding="utf-8")
    assert "dtype" in source
    assert "int32" in source
