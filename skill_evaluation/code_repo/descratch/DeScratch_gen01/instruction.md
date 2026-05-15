# DeScratch_gen01

## Task Description

Using the DeScratch library, restore the vintage photograph in DeScratch_gen01_input.jpg by removing all visible scratches and damage while preserving the original photographic content. The restoration must maintain the exact original image dimensions of 3008×2000 pixels without any cropping, padding, or resizing artifacts. Save the final restored photograph as a PNG file that shows the scratches removed while keeping all other photographic details intact, including the storefront signage, architectural elements, and tonal characteristics of the aged photograph.

## Expected Output

A single PNG image file containing the restored photograph with scratches removed. The output must be exactly 3008×2000 pixels matching the input dimensions, use RGB color space, and show successful removal of linear scratch artifacts while preserving the underlying photographic content including text, architectural details, and the vintage aesthetic. The file must be a valid PNG with no compression artifacts that would indicate intermediate JPEG conversion.

## Runtime Interface

- Inputs: /workspace/input/DeScratch_gen01_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/restored_photo.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
