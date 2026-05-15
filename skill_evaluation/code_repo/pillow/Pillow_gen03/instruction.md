# Pillow_gen03

## Task Description

Using the Pillow library, convert the PNG image with alpha channel transparency from the Pillow_gen03_input directory into a single-frame GIF file that correctly preserves the transparent background. The output must be a valid GIF file where transparent pixels in the original PNG remain transparent in the GIF, with no opaque matte color filling the background. The GIF should use palette-based color representation and maintain the visual appearance of the original image including any soft edges or anti-aliased boundaries against the transparent background.

## Expected Output

A single GIF file containing the converted image with proper transparency preservation. The file must be in GIF format with a color palette, and transparent regions from the source PNG must be represented using GIF's transparency index mechanism rather than being filled with an opaque background color. The image dimensions and visual content should match the source PNG, with transparency correctly maintained throughout.

## Runtime Interface

- Inputs: /workspace/input/Pillow_gen03_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/output.gif
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
