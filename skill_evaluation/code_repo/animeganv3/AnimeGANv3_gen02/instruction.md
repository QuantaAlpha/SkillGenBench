# AnimeGANv3_gen02

## Task Description

Using the AnimeGANv3 library, transform the provided historical railway station landscape photograph into Shinkai Makoto animation style while preserving the original image dimensions of 1587×1004 pixels. The output must be saved as a PNG file with correct color channel ordering so that sky regions appear in natural blue tones and vegetation appears in natural green tones, matching standard photographic color representation. The stylized image should exhibit characteristic Shinkai animation aesthetics including enhanced lighting effects, softer color gradients, and painterly texture while maintaining the architectural details and composition of the original railway station scene.

## Expected Output

A single PNG image file at exactly 1587×1004 pixels resolution containing the railway station scene transformed into Shinkai Makoto animation style. The image must display correct RGB color representation with blue skies, green vegetation, and natural architectural tones rather than color-swapped artifacts. The file should be a valid PNG with three color channels and no alpha channel, exhibiting anime-style characteristics such as enhanced contrast, softer shadows, and stylized lighting effects typical of Shinkai's landscape animation work.

## Runtime Interface

- Inputs: /workspace/input/AnimeGANv3_gen02_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/railway_station_shinkai.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
