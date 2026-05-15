# DeOldify_gen01

## Task Description

Using the DeOldify library, colorize the provided black-and-white snowy Seattle street photograph with the stable model to minimize artifacts in complex textures (snow, building facades, and street detail), and save exactly one restored color result as a PNG named `colorized_candidate_005.png` that preserves the original pixel dimensions and is a true 3-channel RGB image (not grayscale, not paletted).

## Expected Output

One file: `colorized_candidate_005.png` (PNG). It must open successfully, match the input resolution (3038x2432), be stored in RGB mode (3 channels), and contain visible color information (not a grayscale image saved in RGB).

## Runtime Interface

- Inputs: /workspace/input/DeOldify_gen01_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/colorized_candidate_005.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
