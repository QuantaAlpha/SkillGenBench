# MoviePy_gen01

## Task Description

Using the MoviePy library, resize the provided video file to exactly 640 by 480 pixels while maintaining the original aspect ratio. The input video is 1920x1080, so the resized output must preserve the 16:9 aspect ratio by adding black padding bars (letterboxing) to fill the 640x480 frame. The output must be saved as an MP4 file with H.264 encoding. Ensure the entire original video content remains visible without cropping or distortion, and the final dimensions are precisely 640 pixels wide by 480 pixels tall.

## Expected Output

An MP4 video file at exactly 640x480 resolution containing the resized butterfly footage. The video must maintain the original 16:9 aspect ratio by adding black horizontal bars at the top and bottom of the frame (letterboxing). The original video content should be centered vertically, scaled proportionally to fit the width, with no cropping or aspect ratio distortion. The file must be playable and encoded with standard H.264 codec.

## Runtime Interface

- Inputs: /workspace/input/MoviePy_gen01_input.webm
- Output directory: /workspace/output
- Expected output file: /workspace/output/resized_output.mp4
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
