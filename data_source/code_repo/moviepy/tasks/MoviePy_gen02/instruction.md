# MoviePy_gen02

## Task Description

Using the MoviePy library, load `MoviePy_gen02_input.webm` and produce an MP4 named `watermarked.mp4` that keeps the original visuals and adds a text overlay reading exactly `Sample Watermark` in solid white at the bottom-right corner for the entire duration of the video; the watermark must be inset from the right and bottom edges by a consistent small margin (not touching the borders) and must remain visible (not flashing on/off) from the first frame through the last frame.

## Expected Output

One video file, `watermarked.mp4` (MP4 container), with the same resolution and duration as the input clip, where the text `Sample Watermark` is continuously present in the bottom-right corner with a small inset margin and is clearly visible as white text on all frames.

## Runtime Interface

- Inputs: /workspace/input/MoviePy_gen02_input.webm
- Output directory: /workspace/output
- Expected output file: /workspace/output/watermarked.mp4
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
