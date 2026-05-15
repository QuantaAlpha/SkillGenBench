# MoviePy_gen04

## Task Description

Using the MoviePy library, take `MoviePy_gen04_input.webm` and produce an MP4 named `candidate_002_640x480.mp4` whose video frames are exactly 640x480 while preserving the source aspect ratio; any size mismatch must be handled by adding symmetric letterboxing/pillarboxing (no cropping and no geometric distortion). The padded area must be solid black and the content must remain centered for the full duration.

## Expected Output

One file: `candidate_002_640x480.mp4` (MP4 container) with a valid video track whose decoded frame size is exactly 640x480 for the entire clip, with preserved aspect ratio and black padding bars as needed (centered, symmetric), and no cropping/stretching.

## Runtime Interface

- Inputs: /workspace/input/MoviePy_gen04_input.webm
- Output directory: /workspace/output
- Expected output file: /workspace/output/candidate_002_640x480.mp4
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
