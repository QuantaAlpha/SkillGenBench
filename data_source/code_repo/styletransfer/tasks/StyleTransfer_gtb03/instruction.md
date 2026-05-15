# StyleTransfer_gtb03

## Task Description

Using the StyleTransfer repository, reconstruct an image from the content features in /workspace/input/StyleTransfer_gtb03_input_01.jpg and style features in /workspace/input/StyleTransfer_gtb03_input_02.jpg, then save it as reconstructed_styled.jpg.

## Expected Output

Produce the required output artifact.

## Runtime Interface

- Inputs: /workspace/input/StyleTransfer_gtb03_input_01.jpg, /workspace/input/StyleTransfer_gtb03_input_02.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/reconstructed_styled.jpg
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
