# AnimeGANv3_gen05

## Task Description

Using the AnimeGANv3 library, transform the provided portrait photograph into Hayao Miyazaki animation style. The input image shows a man outdoors by a creek with natural lighting. Apply the pre-trained Hayao model to produce an anime-styled portrait that preserves the original photographic composition while converting it to the characteristic hand-drawn animation aesthetic. Save the stylized result as a PNG image file. The output must maintain correct color representation with natural skin tones appearing warm and natural elements like water and foliage displaying their expected hues.

## Expected Output

A PNG image file containing the anime-styled transformation of the input portrait. The output should display the characteristic Hayao Miyazaki animation aesthetic with simplified color palettes, cel-shaded regions, and hand-drawn texture qualities. Critical requirement: the color channels must be correctly ordered so that skin tones appear in warm peachy-beige ranges, water appears blue-green, and vegetation appears in natural green tones, not with red-blue channel inversion artifacts.

## Runtime Interface

- Inputs: /workspace/input/AnimeGANv3_gen05_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/anime_portrait.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
