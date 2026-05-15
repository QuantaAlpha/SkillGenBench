# DeOldify_gen04

## Task Description

Using the DeOldify library, restore and colorize the provided pre-WWI village photograph to produce a high-quality RGB image with minimal artifacts. The input is a degraded historical grayscale photograph that requires careful processing to avoid introducing color bleeding or texture artifacts in areas with damaged emulsion or fading. Save the final colorized and restored photograph as a standard RGB image file that preserves the historical character while adding natural, stable colorization.

## Expected Output

A colorized RGB image file in PNG or JPEG format with dimensions matching or proportional to the input image (1549×975 pixels or scaled variant). The output must show stable colorization with minimal artifacts, particularly in degraded texture areas, avoiding the excessive vibrancy or color bleeding characteristic of aggressive artistic rendering. The file must be a valid RGB image readable by standard image libraries.

## Runtime Interface

- Inputs: /workspace/input/DeOldify_gen04_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/colorized_village.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
