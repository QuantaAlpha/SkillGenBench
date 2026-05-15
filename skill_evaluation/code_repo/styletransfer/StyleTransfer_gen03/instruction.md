# StyleTransfer_gen03

## Task Description

Using the StyleTransfer library, perform neural style transfer on the paired inputs in `StyleTransfer_gen03_input` using content initialization (init=content) to preserve the mountain landscape structure, and save exactly one final stylized RGB PNG as `data/output-images/content_stylized_style_init-content.png` inside `/workspace/repos/StyleTransfer`.

## Expected Output

One stylized RGB PNG image saved as `/workspace/repos/StyleTransfer/data/output-images/content_stylized_style_init-content.png`. The image must be readable, non-empty, and clearly preserve the content-layout bias implied by content initialization.

## Runtime Interface

- Inputs: /workspace/input/StyleTransfer_gen03_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/data/output-images/content_stylized_style_init-content.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
