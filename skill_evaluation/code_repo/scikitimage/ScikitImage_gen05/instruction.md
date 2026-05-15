# ScikitImage_gen05

## Task Description

Using the ScikitImage library, analyze the binary mask image provided in the input directory to identify all distinct connected components and produce a colorized visualization where each separate component is rendered in a unique RGB color. The output must be an RGB PNG image with the same dimensions as the input mask, where background pixels remain black and each connected foreground region is assigned a visually distinct color. Save the colorized label visualization as a single PNG file.

## Expected Output

A single RGB PNG image file with identical dimensions to the input binary mask. Each connected component in the input mask must appear as a distinct solid color in the output, while all background pixels (originally zero-valued) remain black. The image must use 8-bit RGB color depth and preserve the exact pixel dimensions of the input.

## Runtime Interface

- Inputs: /workspace/input/ScikitImage_gen05_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/labeled_components.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
