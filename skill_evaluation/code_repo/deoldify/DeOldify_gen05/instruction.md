# DeOldify_gen05

## Task Description

Using the DeOldify library, colorize the grayscale photograph of the boy with the donkey to produce a natural-looking color image with realistic skin tones that minimize blue color bias. The input image shows human and animal subjects from the 1920s era and requires careful color restoration that preserves authentic flesh tones without artificial blue tinting. Save the colorized result as a PNG file that maintains the original image dimensions and produces skin tones that appear photographically natural rather than artistically enhanced.

## Expected Output

A colorized PNG image file with dimensions 3546×2144 pixels showing the boy and donkey scene with natural color restoration. The output must exhibit realistic skin tones on the human subject without noticeable blue color bias, using color values that reflect authentic photographic flesh tones rather than vibrant artistic interpretation. The file must be in RGB color space with proper PNG encoding.

## Runtime Interface

- Inputs: /workspace/input/DeOldify_gen05_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/colorized_portrait.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
