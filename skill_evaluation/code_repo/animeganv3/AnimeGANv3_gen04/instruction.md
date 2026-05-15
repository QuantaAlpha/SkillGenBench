# AnimeGANv3_gen04

## Task Description

Using the AnimeGANv3 library, transform the provided mountain landscape photograph into Shinkai Makoto animation style while preserving the original image dimensions. The output must be a properly color-corrected image file suitable for standard image viewers, with the anime stylization applied to capture the characteristic lighting, color palette, and atmospheric effects of Shinkai's visual style. Save the transformed result as a PNG file that maintains the 2048×1365 pixel dimensions of the source photograph.

## Expected Output

A PNG image file at 2048×1365 pixels showing the mountain camping landscape transformed into Shinkai Makoto animation style with correct RGB color channel ordering. The image must display proper color representation when opened in standard image viewers, with blues appearing as blues and warm tones appearing as warm tones, not color-swapped. The file must preserve the original aspect ratio and dimensions while exhibiting anime-style characteristics such as enhanced atmospheric effects, stylized clouds, and characteristic color grading.

## Runtime Interface

- Inputs: /workspace/input/AnimeGANv3_gen04_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/shinkai_landscape.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
