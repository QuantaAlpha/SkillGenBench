# ScikitImage_gen06

## Task Description

Using the ScikitImage library, clean the binary mask in `ScikitImage_gen06_input.png` by removing small isolated specks while keeping the main foreground region(s) intact, and save the result as `cleaned_mask.png` as a single-channel 8-bit PNG with exactly two possible pixel values (background=0, foreground=255) and the same width and height as the input.

## Expected Output

One file named `cleaned_mask.png`, PNG format, single-channel (grayscale) 8-bit image, exactly 100x100 pixels, containing only values 0 and 255 (no other grayscale levels), representing the despeckled mask.

## Runtime Interface

- Inputs: /workspace/input/ScikitImage_gen06_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/cleaned_mask.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
