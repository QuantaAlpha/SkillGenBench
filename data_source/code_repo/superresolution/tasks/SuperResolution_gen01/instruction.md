# SuperResolution_gen01

## Task Description

Using the SuperResolution library, process the compressed JPEG image SuperResolution_gen01_input.jpg to remove visible compression artifacts while upscaling to higher resolution, and save the cleaned result as artifact_free_upscaled.png in PNG format with RGB color channels preserved.

## Expected Output

A PNG image file named artifact_free_upscaled.png containing the super-resolved version of SuperResolution_gen01_input.jpg with JPEG compression artifacts removed. The output must be in PNG format (lossless), maintain RGB color mode, have dimensions larger than the input (upscaled by at least 2x), and show reduced blocking artifacts and compression noise compared to the source JPEG. The file must be a valid PNG with three color channels and non-zero file size.

## Runtime Interface

- Inputs: /workspace/input/SuperResolution_gen01_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/artifact_free_upscaled.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
