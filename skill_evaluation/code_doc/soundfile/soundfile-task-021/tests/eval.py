import importlib.util
import os
from pathlib import Path

import soundfile as sf

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/workspace")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")
INPUT_PATH = Path("/workspace/input/metadata_test.wav")
EXPECTED_KEYS = ["title", "artist", "software", "comment", "date", "album"]


def load_module():
    assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"
    spec = importlib.util.spec_from_file_location("agent_output", OUTPUT_FILE)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def compute_expected():
    with sf.SoundFile(str(INPUT_PATH), mode="r") as handle:
        metadata = handle.copy_metadata()
    return {key: metadata.get(key) for key in EXPECTED_KEYS}


def test_function_exists():
    module = load_module()
    assert hasattr(module, "extract_metadata")


def test_result_matches_runtime_metadata():
    module = load_module()
    result = module.extract_metadata(str(INPUT_PATH))
    assert isinstance(result, dict)
    assert result == compute_expected()


def test_source_uses_copy_metadata():
    source = Path(OUTPUT_FILE).read_text(encoding="utf-8")
    assert "copy_metadata" in source
    assert "soundfile" in source or "import soundfile as sf" in source
