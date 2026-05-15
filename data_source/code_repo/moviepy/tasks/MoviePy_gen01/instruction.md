# MoviePy_gen01

## Task Description

Using the MoviePy library, take `MoviePy_gen01_input.webm` and produce an MP4 version that is exactly 640x480 pixels while preserving the original aspect ratio (no stretching); if needed, add letterboxing or pillarboxing padding to fill the frame, with the original video centered. Keep the full original duration (no trimming) and include the original audio if present. Write the result as a single file named `butterfly_640x480.mp4`.

## Expected Output

One video file `butterfly_640x480.mp4` in MP4 format that opens successfully, has a displayed frame size of exactly 640x480, shows the original content centered with padding (no geometric distortion), and has essentially the same duration as the input (allowing only minor container rounding).

## Runtime Interface

- Inputs: /workspace/input/MoviePy_gen01_input.webm
- Output directory: /workspace/output
- Expected output file: /workspace/output/butterfly_640x480.mp4
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
