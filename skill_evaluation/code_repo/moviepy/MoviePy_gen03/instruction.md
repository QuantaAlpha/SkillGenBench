# MoviePy_gen03

## Task Description

Using the MoviePy library, add a text overlay displaying "Sample Watermark" to the provided video file. The text must appear at the bottom-right corner of the video frame with a 10-pixel margin from both the right edge and bottom edge. The watermark must be visible throughout the entire duration of the video. The text should use white color with font size 24. Save the result as an MP4 file with the original video resolution and frame rate preserved.

## Expected Output

An MP4 video file with identical duration, resolution, and frame rate as the input video. The output must contain a white text overlay reading "Sample Watermark" positioned exactly 10 pixels from the bottom-right corner of the frame, visible continuously from the first frame to the last frame of the video.

## Runtime Interface

- Inputs: /workspace/input/MoviePy_gen03_input.webm
- Output directory: /workspace/output
- Expected output file: /workspace/output/watermarked_output.mp4
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
