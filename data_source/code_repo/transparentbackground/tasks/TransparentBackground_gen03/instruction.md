# TransparentBackground_gen03

## Task Description

Using the TransparentBackground library, remove the background from `TransparentBackground_gen03_input.jpg` (monarch butterfly on a plant) and export a single transparent cutout image as a PNG that preserves the original pixel dimensions exactly. The output must be an RGBA PNG with a genuinely transparent background encoded in the alpha channel (not a solid-color replacement background, and not a cropped or resized canvas).

## Expected Output

One PNG file containing the background-removed butterfly cutout: format PNG, color mode RGBA, width 3008 and height 2000 exactly, with a non-empty alpha channel that includes transparent pixels for background areas.

## Runtime Interface

- Inputs: /workspace/input/TransparentBackground_gen03_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/butterfly_cutout.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
