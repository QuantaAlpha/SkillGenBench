# SuperResolution_gen03

## Task Description

Using the SuperResolution library, super-resolve the input image by 4× using the pre-trained RDN PSNR model and produce two output files in the current directory: a PNG image named `sr_output.png` containing the upscaled result, and a NumPy array file named `sr_output.npy` containing the exact pixel data that was saved to the PNG. The NumPy array must have shape (H×W×3) matching the PNG dimensions and must use uint8 dtype with values in the range 0-255, exactly as stored in the PNG file.

## Expected Output

Two files: `sr_output.png` (a 4× upscaled PNG image with dimensions 512×384) and `sr_output.npy` (a NumPy array with shape (384, 512, 3), dtype uint8, and values in range 0-255 that exactly match the pixel data stored in the PNG file).

## Runtime Interface

- Inputs: /workspace/input/SuperResolution_gen03_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/sr_output.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
