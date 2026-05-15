# ScikitImage_gen05

## Task Description

Using the ScikitImage library, load `ScikitImage_gen05_input.npy` as an image-like 2D array, convert it into a binary mask by treating all strictly positive values as foreground and all other values as background, then compute connected components on the foreground (8-connectivity), and finally export a colorized RGB visualization PNG where each connected component has a distinct color while the background remains pure black; the output image must have the same width and height as the input array and must be saved as a PNG.

## Expected Output

One PNG file containing an RGB connected-components visualization of `ScikitImage_gen05_input.npy` after binarization (value > 0 is foreground) and 8-connected component labeling, with background pixels exactly black (0,0,0) and each non-background component assigned a distinct non-black color, at the same spatial dimensions as the input.

## Runtime Interface

- Inputs: /workspace/input/ScikitImage_gen05_input.npy
- Output directory: /workspace/output
- Expected output file: /workspace/output/components_viz.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
