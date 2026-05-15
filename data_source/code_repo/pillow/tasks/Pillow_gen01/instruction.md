# Pillow_gen01

## Task Description

Using the Pillow library, convert the provided input image in `Pillow_gen01_input` into a single-frame, palette-based GIF that preserves the transparent background correctly (no matte/flattened background), and save exactly one output file named `output.gif`; ensure the result is not animated (exactly one frame) and that the background remains truly transparent when viewed over both light and dark backgrounds.

## Expected Output

One file `output.gif` (GIF format), readable by standard decoders, containing exactly one frame (non-animated) and using a correct transparency index so that transparent regions remain transparent (not filled with any solid matte color).

## Runtime Interface

- Inputs: /workspace/input/Pillow_gen01_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/output.gif
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
