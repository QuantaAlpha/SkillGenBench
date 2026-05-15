# StyleTransfer_gen04

## Task Description

Using the StyleTransfer library, apply neural style transfer to create a stylized version of the provided content image using any available style image from the repository's style collection. Save the final stylized output as a PNG image file with RGB color mode (three channels, no alpha transparency) in the data/output-images/ directory. The output filename should follow the repository's naming convention that incorporates both the content image name and the style image name. Ensure the image is properly converted from the internal tensor representation to standard RGB format suitable for viewing and further processing.

## Expected Output

A single PNG image file saved in the data/output-images/ directory. The file must be in RGB color mode with exactly three channels (red, green, blue) and no alpha transparency channel. The filename must follow the repository's convention of combining the content image basename and style image basename. The image dimensions should match the processed content image size, and pixel values must be properly scaled to the 0-255 range as standard 8-bit RGB.

## Runtime Interface

- Inputs: /workspace/input/StyleTransfer_gen04_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/data/output-images/candidate_005_<style_name>.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
