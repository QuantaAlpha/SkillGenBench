# StyleTransfer_gen01

## Task Description

Using the StyleTransfer library, apply neural style transfer to the paired inputs in `StyleTransfer_gen01_input` (portrait as content, painterly child-and-geese artwork as style) by placing the two images into the repository's default content and style image folders under `/workspace/repos/StyleTransfer`, then generating exactly one stylized result saved as the RGB PNG `data/output-images/content_stylized_style.png` (do not invent your own filename and do not overwrite other outputs).

## Expected Output

A single stylized RGB PNG image written to `/workspace/repos/StyleTransfer/data/output-images/content_stylized_style.png`. The file must be readable as a standard 3-channel RGB image and must not be grayscale, alpha-only, or saved outside the repo's default output-images folder.

## Runtime Interface

- Inputs: /workspace/input/StyleTransfer_gen01_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/data/output-images/content_stylized_style.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
