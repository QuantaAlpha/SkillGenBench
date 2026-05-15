# StyleTransfer_gen04

## Task Description

Using the StyleTransfer library, perform neural style transfer using the paired inputs provided in `StyleTransfer_gen04_input` (the butterfly photograph as the content image and the impressionist landscape painting as the style image) and save exactly one final stylized RGB PNG as `data/output-images/content_stylized_style.png` under `/workspace/repos/StyleTransfer`.

## Expected Output

One stylized RGB PNG image saved as `/workspace/repos/StyleTransfer/data/output-images/content_stylized_style.png`. The file must be readable, remain RGB-only, and reflect both the butterfly content structure and the impressionist style palette.

## Runtime Interface

- Inputs: /workspace/input/StyleTransfer_gen04_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/data/output-images/content_stylized_style.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
