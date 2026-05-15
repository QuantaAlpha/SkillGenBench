# StyleTransfer_gen01

## Task Description

Using the StyleTransfer library, generate a stylized output image by applying neural style transfer to combine the content from the butterfly photograph with the artistic style from the impressionist landscape painting provided in the input directory. Save the resulting stylized image as an RGB PNG file in the data/output-images/ directory, following the repository's standard naming convention that derives the output filename from both the content and style image names. Ensure the output preserves the content structure of the butterfly while adopting the painterly texture and color palette of the impressionist style image.

## Expected Output

A single RGB PNG image file saved in data/output-images/ with a filename that follows the repository's convention of combining the content image basename and style image basename. The image should display the butterfly photograph's structural content rendered in the impressionist painting's artistic style, with dimensions and color space matching the repository's default processing pipeline output format.

## Runtime Interface

- Inputs: /workspace/input/StyleTransfer_gen01_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/data/output-images/[content_basename]_[style_basename].png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
