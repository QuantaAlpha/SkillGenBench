# SuperResolution_gtb03

## Task Description

Using the SuperResolution repository with the RRDN (GAN weights) model, upscale the image at /workspace/input/SuperResolution_gtb03_input.png and save the result as super_resolved_rrdn.png.

## Expected Output

Produce the required output artifact.

## Runtime Interface

- Inputs: /workspace/input/SuperResolution_gtb03_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/super_resolved_rrdn.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
