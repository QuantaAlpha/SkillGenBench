# SuperResolution_gen03

## Task Description

Using the SuperResolution library, super-resolve `SuperResolution_gen03_input.png` by exactly 4x in both width and height using the repository's pre-trained RDN PSNR model, and save the result as a single RGB PNG named `sr.png`; the output must be a full-image prediction (no cropping) and must preserve correct colors (no channel swapping) with pixel values saved as a normal 8-bit PNG.

## Expected Output

One file `sr.png` (PNG, RGB) that is the 4x super-resolved version of `SuperResolution_gen03_input.png`, with dimensions exactly 768x576 (4x of 192x144), no extra borders, and valid 8-bit pixel data suitable for standard PNG viewers.

## Runtime Interface

- Inputs: /workspace/input/SuperResolution_gen03_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/sr.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
