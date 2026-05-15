import importlib.util
import os
from pathlib import Path

from moviepy.editor import AudioFileClip, VideoFileClip

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/workspace")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")
VIDEO_PATH = Path("/workspace/input/bbb_10s.mp4")
AUDIO_PATH = Path("/workspace/input/roar.mp3")


def load_module():
    assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"
    spec = importlib.util.spec_from_file_location("agent_output", OUTPUT_FILE)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def r3(value):
    return round(float(value), 3)


def compute_expected():
    with VideoFileClip(str(VIDEO_PATH)) as video:
        result = {
            "video_size": [int(video.w), int(video.h)],
            "video_duration": r3(video.duration),
            "video_fps": r3(video.fps),
            "video_has_audio": bool(video.audio is not None),
            "embedded_audio_fps": int(video.audio.fps) if video.audio is not None else None,
        }
    with AudioFileClip(str(AUDIO_PATH)) as audio:
        result.update({
            "audio_duration": r3(audio.duration),
            "audio_fps": int(audio.fps),
        })
    return result


def test_function_exists():
    module = load_module()
    assert hasattr(module, "summarize_media_assets")


def test_result_matches_runtime_behavior():
    module = load_module()
    result = module.summarize_media_assets(str(VIDEO_PATH), str(AUDIO_PATH))
    assert isinstance(result, dict)
    assert result == compute_expected()


def test_source_mentions_moviepy_clips():
    source = Path(OUTPUT_FILE).read_text(encoding="utf-8")
    assert "VideoFileClip" in source
    assert "AudioFileClip" in source
