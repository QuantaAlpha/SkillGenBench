# AnimeGANv3_gen01

## Task Description

Using the AnimeGANv3 library, transform the provided California mountain landscape photograph (a field of orange poppies with hills and blue sky) into Shinkai Makoto animation style while preserving the original image dimensions. The output must be saved as a PNG file that accurately represents the anime aesthetic with correct color reproduction, particularly maintaining the natural blue sky, green hills, and orange poppy colors of the original scene. The transformation should apply the full anime stylization including enhanced saturation, simplified details, and atmospheric lighting effects typical of Japanese animation backgrounds.

## Expected Output

A PNG image file with the same pixel dimensions as the input (1280×794) containing the anime-styled transformation of the poppy-field landscape. The image must exhibit correct color channel ordering with the blue sky still appearing blue, the green grass/hills still appearing green, and the orange poppies still appearing orange. The file should display characteristic Shinkai Makoto animation aesthetics including enhanced color saturation, simplified geometric forms, atmospheric depth, and the distinctive soft lighting quality found in anime background art.

## Runtime Interface

- Inputs: /workspace/input/AnimeGANv3_gen01_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/anime_landscape.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
