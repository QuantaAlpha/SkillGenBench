# TransparentBackground_gen02

## Task Description

Using the TransparentBackground library, run background removal on `TransparentBackground_gen02_input.jpg` in fast mode and save a single output image named `cutout_fast.png` as a PNG with an actual transparent background (RGBA with a non-trivial alpha channel), keeping the exact same pixel dimensions as the input (1275x925) and without adding any solid-color background behind the subject.

## Expected Output

One file `cutout_fast.png`: a PNG image that opens successfully, is 1275x925 pixels, is RGBA (has an alpha channel), and contains meaningful transparency (some pixels have alpha less than 255) corresponding to the removed background.

## Runtime Interface

- Inputs: /workspace/input/TransparentBackground_gen02_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/cutout_fast.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
