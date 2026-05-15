# MoviePy_gen02

## Task Description

Using the MoviePy library, apply a fade-in effect for the first 2 seconds and a fade-out effect for the last 2 seconds to the provided video file. Both the visual and audio components must fade synchronously, meaning the audio should gradually increase from silence during the first 2 seconds and gradually decrease to silence during the final 2 seconds, matching the visual fade timing exactly. Save the result as an MP4 file with H.264 video codec and AAC audio codec.

## Expected Output

A single MP4 video file containing the transformed butterfly clip with synchronized audiovisual fades. The output must have fade-in applied to both picture and sound for the first 2 seconds (starting from black/silence and reaching full brightness/volume) and fade-out applied to both for the last 2 seconds (ending in black/silence). The video codec must be H.264 and audio codec must be AAC. The middle portion between fades should display and play at normal levels.

## Runtime Interface

- Inputs: /workspace/input/MoviePy_gen02_input.webm
- Output directory: /workspace/output
- Expected output file: /workspace/output/faded_output.mp4
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
