# TransparentBackground_gen01

## Task Description

Using the TransparentBackground library, process the cat photograph to create a semi-transparent overlay version suitable for compositing operations, where the background has been removed and replaced with partial transparency to allow underlying layers to show through. Save the result as candidate_002_overlay.png with exactly 4 channels in RGBA format optimized for overlay blending.

## Expected Output

A PNG image file named candidate_002_overlay.png containing exactly 4 channels (RGBA) where the cat subject is preserved with full opacity and the background regions have been removed and replaced with appropriate alpha transparency for overlay compositing. The file must use PNG format to preserve the alpha channel, have dimensions matching the processed input, and contain non-zero alpha values in the transparency mask to enable proper overlay blending operations.

## Runtime Interface

- Inputs: /workspace/input/TransparentBackground_gen01_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/candidate_002_overlay.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
