# MoviePy media metadata summary

Implement `agent_output.py` with a function:

```python
def summarize_media_assets(video_path: str, audio_path: str) -> dict:
    ...
```

The function must:
- open the provided MP4 file with `VideoFileClip`,
- open the provided MP3 file with `AudioFileClip`,
- and return a dictionary with exactly these keys:
  - `video_size`
  - `video_duration`
  - `video_fps`
  - `video_has_audio`
  - `embedded_audio_fps`
  - `audio_duration`
  - `audio_fps`

Requirements:
- use MoviePy to inspect the assets,
- do not call external tools directly,
- round durations and frame rates to three decimals before returning,
- close the opened clips.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
