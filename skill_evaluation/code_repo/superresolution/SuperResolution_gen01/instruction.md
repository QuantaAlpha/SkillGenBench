# SuperResolution_gen01

## Task Description

Using the SuperResolution library, apply the artifact-cancelling pre-trained model to the input image and produce a 4× super-resolved output. The input image contains compression artifacts and complex natural textures that require specialized noise cancellation during upscaling. Save the result as a PNG file that preserves the artifact-cancelled quality and has dimensions exactly four times larger in both width and height compared to the input. The output must be a valid RGB PNG with proper pixel value ranges and no processing artifacts introduced during the save operation.

## Expected Output

A single PNG image file with dimensions 512×512 pixels (4× the input 128×128 dimensions). The image must be in RGB format with 8-bit color depth per channel, properly normalized to the 0-255 range, and saved without introducing additional compression artifacts or value overflow issues. The file must open successfully in standard image viewers and contain the super-resolved version of the input texture with artifact cancellation applied.

## Runtime Interface

- Inputs: /workspace/input/SuperResolution_gen01_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/sr_noise_cancel.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
