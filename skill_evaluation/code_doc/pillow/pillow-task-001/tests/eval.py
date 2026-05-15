import importlib.util
import os
from pathlib import Path

import pytest
from PIL import Image, ImageChops

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/workspace")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")
INPUT_DIR = Path("/workspace/input")


def load_module():
    assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"
    spec = importlib.util.spec_from_file_location("agent_output", OUTPUT_FILE)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def compute_expected():
    a = Image.open(INPUT_DIR / "chops_over1.png").convert("L")
    b = Image.open(INPUT_DIR / "chops_over2.png").convert("L")
    clipped = ImageChops.add(a, b)
    modulo = ImageChops.add_modulo(a, b)
    center = (a.width // 2, a.height // 2)
    return {
        "size": [a.width, a.height],
        "pixel_add": int(clipped.getpixel(center)),
        "pixel_add_modulo": int(modulo.getpixel(center)),
    }


def test_function_exists():
    module = load_module()
    assert hasattr(module, "compare_add_modes")


def test_result_matches_runtime_behavior():
    module = load_module()
    result = module.compare_add_modes(str(INPUT_DIR / "chops_over1.png"), str(INPUT_DIR / "chops_over2.png"))
    assert isinstance(result, dict)
    assert result == compute_expected()


def test_source_uses_imagechops():
    source = Path(OUTPUT_FILE).read_text(encoding="utf-8")
    assert "ImageChops" in source
    assert "add_modulo" in source
