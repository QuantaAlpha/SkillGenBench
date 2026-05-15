import importlib.util
import os
from pathlib import Path

import numpy as np
from PIL import Image
from skimage.feature import corner_harris, corner_peaks

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/workspace")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")
INPUT_PATH = Path("/workspace/input/corner_cross.png")


def load_module():
    assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"
    spec = importlib.util.spec_from_file_location("agent_output", OUTPUT_FILE)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def compute_expected():
    image = np.asarray(Image.open(INPUT_PATH).convert("L"), dtype=float) / 255.0
    response = corner_harris(image)
    peaks = corner_peaks(response, min_distance=1, threshold_rel=0.01)
    points = sorted([[int(r), int(c)] for r, c in peaks.tolist()])
    return {
        "response_shape": [int(response.shape[0]), int(response.shape[1])],
        "count": len(points),
        "first_points": points[:8],
    }


def test_function_exists():
    module = load_module()
    assert hasattr(module, "detect_corner_summary")


def test_result_matches_runtime_behavior():
    module = load_module()
    result = module.detect_corner_summary(str(INPUT_PATH))
    assert isinstance(result, dict)
    assert result == compute_expected()


def test_source_mentions_corner_pipeline():
    source = Path(OUTPUT_FILE).read_text(encoding="utf-8")
    assert "corner_harris" in source
    assert "corner_peaks" in source
