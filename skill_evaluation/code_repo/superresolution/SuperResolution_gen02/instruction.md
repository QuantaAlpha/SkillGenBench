# SuperResolution_gen02

## Task Description

Using the SuperResolution library, convert the provided RGB leaf texture image to grayscale, then super-resolve it by 4× using the pre-trained RDN PSNR model and save the result as a PNG file. The input image should first be converted to grayscale to simulate processing single-channel imagery, then upscaled to produce an output that is exactly four times larger in both width and height than the grayscale version. The final output must be a valid grayscale PNG image with dimensions 640×480 pixels that preserves the fine vein structure detail from the original leaf texture.

## Expected Output

A grayscale PNG image file named `sr_gray.png` with exact dimensions of 640 pixels width by 480 pixels height (4× the 160×120 grayscale input dimensions). The image must be in grayscale format (single-channel or RGB with identical channel values) and must contain upscaled leaf texture detail that is visually consistent with a 4× super-resolution of the grayscale source. The file must be a valid PNG that can be opened by standard image libraries.

## Runtime Interface

- Inputs: /workspace/input/SuperResolution_gen02_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/sr_gray.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
