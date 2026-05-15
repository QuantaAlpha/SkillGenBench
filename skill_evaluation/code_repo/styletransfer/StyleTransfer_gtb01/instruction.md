# StyleTransfer_gtb01

## Task Description

Using the StyleTransfer repository, apply the style image at /workspace/input/StyleTransfer_gtb01_input_02.jpg to the content image at /workspace/input/StyleTransfer_gtb01_input_01.jpg and save the stylized output as styled_image.jpg.

## Expected Output

Produce the required output artifact.

## Runtime Interface

- Inputs: /workspace/input/StyleTransfer_gtb01_input_01.jpg, /workspace/input/StyleTransfer_gtb01_input_02.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/styled_image.jpg
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
