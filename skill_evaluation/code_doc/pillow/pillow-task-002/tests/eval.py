import importlib.util
import os
from pathlib import Path

from PIL import Image, ImageSequence

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/workspace")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")
INPUT_DIR = Path("/workspace/input")
APNG_PATH = Path("/workspace/output/generated_sequence.png")


def load_module():
    assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"
    spec = importlib.util.spec_from_file_location("agent_output", OUTPUT_FILE)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def compute_expected():
    frames = [
        Image.open(INPUT_DIR / "frame1.png").convert("RGBA"),
        Image.open(INPUT_DIR / "frame2.png").convert("RGBA"),
        Image.open(INPUT_DIR / "frame3.png").convert("RGBA"),
    ]
    APNG_PATH.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        APNG_PATH,
        save_all=True,
        append_images=frames[1:],
        format="PNG",
        duration=[100, 100, 100],
        loop=0,
        disposal=[2, 2, 2],
        blend=[0, 0, 0],
    )
    reloaded = Image.open(APNG_PATH)
    pixels = []
    for frame in ImageSequence.Iterator(reloaded):
        rgba = frame.convert("RGBA")
        center = (rgba.width // 2, rgba.height // 2)
        pixels.append([int(v) for v in rgba.getpixel(center)])
    return {
        "frame_count": len(pixels),
        "size": [frames[0].width, frames[0].height],
        "center_pixels": pixels,
    }


def test_function_exists():
    module = load_module()
    assert hasattr(module, "summarize_apng_sequence")


def test_result_matches_runtime_behavior():
    module = load_module()
    result = module.summarize_apng_sequence(
        [str(INPUT_DIR / "frame1.png"), str(INPUT_DIR / "frame2.png"), str(INPUT_DIR / "frame3.png")],
        str(APNG_PATH),
    )
    assert isinstance(result, dict)
    assert result == compute_expected()


def test_source_mentions_apng_parameters():
    source = Path(OUTPUT_FILE).read_text(encoding="utf-8")
    assert "save_all" in source
    assert "append_images" in source
    assert "disposal" in source
    assert "blend" in source
