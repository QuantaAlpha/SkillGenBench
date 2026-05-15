# SuperResolution_gen04

## Task Description

Using the SuperResolution library, apply artifact-cancelling super-resolution to the input image SuperResolution_gen04_input.png and save the result as a 4× upscaled PNG file named sr_noise_cancel.png. The output must use the pre-trained model specifically designed for artifact cancellation rather than standard PSNR-driven upscaling. Ensure the resulting image is exactly four times larger in both width and height compared to the input, saved in PNG format with proper color channel preservation.

## Expected Output

A PNG image file named sr_noise_cancel.png with dimensions 960×720 pixels (4× the input dimensions of 240×180). The image must be generated using the artifact-cancelling variant of the RDN model, which applies noise suppression preprocessing during super-resolution. The file must be a valid PNG with RGB color channels preserved from the original mountain landscape input.

## Runtime Interface

- Inputs: /workspace/input/SuperResolution_gen04_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/sr_noise_cancel.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
