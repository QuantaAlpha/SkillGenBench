# AnimeGANv3_gen03

## Task Description

Using the AnimeGANv3 library, transform the provided mountain monument landscape photograph into Hayao Miyazaki animation style. The input image shows a natural outdoor scene that should be converted to match the distinctive visual aesthetic of Studio Ghibli films. Save the stylized result as a PNG image file that preserves the original image dimensions and maintains correct color representation. The output must display natural sky blues, earth tones, and vegetation greens characteristic of Miyazaki's animation style without any color channel artifacts or inversions.

## Expected Output

A PNG format image file with dimensions 1280×1024 pixels containing the anime-styled transformation of the mountain monument landscape. The output must exhibit the characteristic soft lighting, painterly textures, and color palette associated with Hayao Miyazaki animation style, with correct color channel ordering showing blue skies, natural earth tones for rock formations, and appropriate green hues for any vegetation. The image should display no color channel swapping artifacts such as red skies or blue rocks.

## Runtime Interface

- Inputs: /workspace/input/AnimeGANv3_gen03_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/miyazaki_landscape.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
