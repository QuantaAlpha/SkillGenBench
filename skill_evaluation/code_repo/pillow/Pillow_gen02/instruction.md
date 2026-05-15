# Pillow_gen02

## Task Description

Using the Pillow library, convert the provided palette-mode PNG image with transparency into a single-frame GIF file that correctly preserves the transparent background. The input image uses an indexed color palette with a designated transparent color index. The output GIF must maintain the same transparency behavior as the source, with transparent pixels remaining transparent and no unintended opaque background or matte color appearing in the converted file. Save the result as a standard GIF file with proper transparency index preservation.

## Expected Output

A single-frame GIF image file that maintains the exact same visual transparency as the source palette-mode PNG. The GIF must use indexed color mode with a correctly configured transparency index, ensuring that pixels that were transparent in the source remain transparent in the output. The file must be a valid GIF format readable by standard image viewers, with dimensions matching the source image (50×50 pixels) and no opaque background fill where transparency should exist.

## Runtime Interface

- Inputs: /workspace/input/Pillow_gen02_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/output.gif
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
