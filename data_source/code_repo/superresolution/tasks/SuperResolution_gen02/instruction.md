# SuperResolution_gen02

## Task Description

Using the SuperResolution library, super-resolve `SuperResolution_gen02_input.png` by 4x with the pretrained RDN PSNR model and save the result as a PNG named `sr.png`; the output must preserve the original scene content (no cropping, no borders), and its width and height must each be exactly 4x the input image.

## Expected Output

A single file `sr.png` in PNG format that is a 4x super-resolved version of `SuperResolution_gen02_input.png`, with exact dimensions 512x512 (since the input is 128x128), and visually consistent content (same framing, no padding/cropping, no panel montage).

## Runtime Interface

- Inputs: /workspace/input/SuperResolution_gen02_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/sr.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
