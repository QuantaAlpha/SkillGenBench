# MoviePy_gen04

## Task Description

Using the MoviePy library, apply a smooth fade-in effect for the first 2 seconds and a smooth fade-out effect for the last 2 seconds of the provided video file. The fade-in should transition from complete black to full visibility over exactly 2.0 seconds from the start, and the fade-out should transition from full visibility to complete black over exactly 2.0 seconds before the end. Save the result as an MP4 file that preserves the original video resolution, frame rate, and audio track. The output file should be named faded_output.mp4 and the transitions must be smooth with no abrupt jumps or artifacts.

## Expected Output

An MP4 video file named faded_output.mp4 that contains the complete original video content with smooth opacity transitions applied. The first 2.0 seconds should show a gradual fade-in from black, the middle section should display at full opacity, and the final 2.0 seconds should show a gradual fade-out to black. The video must maintain the original resolution, frame rate, and include the original audio track synchronized with the visual content.

## Runtime Interface

- Inputs: /workspace/input/MoviePy_gen04_input.webm
- Output directory: /workspace/output
- Expected output file: /workspace/output/faded_output.mp4
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
