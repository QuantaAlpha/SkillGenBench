# MoviePy_gen03

## Task Description

Using the MoviePy library, extract a subclip from `MoviePy_gen03_input.webm` that starts exactly at 10.0 seconds and ends exactly at 15.0 seconds (5.0 seconds total), and save it as an H.264/AAC MP4 file named `trim_10s_5s.mp4`; the output must preserve the original frame size, include audio if present in the source, and the clip must play for the full 5.0 seconds without freezing the last frame early.

## Expected Output

One video file `trim_10s_5s.mp4` in MP4 container format containing the segment from 10.000s to 15.000s of the input, with a realized playback duration of 5.000 seconds (within a tight tolerance), same resolution as the source, and valid decodable video (and audio track if the input has one).

## Runtime Interface

- Inputs: /workspace/input/MoviePy_gen03_input.webm
- Output directory: /workspace/output
- Expected output file: /workspace/output/trim_10s_5s.mp4
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
