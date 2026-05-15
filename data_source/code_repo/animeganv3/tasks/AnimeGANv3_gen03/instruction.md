# AnimeGANv3_gen03

## Task Description

Using the AnimeGANv3 library, transform the provided image `AnimeGANv3_gen03_input.jpg` into a Hayao Miyazaki animation style result using the repository's pre-trained model, and write exactly one output image named `hayao_candidate_010.png` as an 8-bit RGB PNG (no alpha channel) that preserves the input image's width and height exactly.

## Expected Output

One file: `hayao_candidate_010.png`, a readable PNG image in Miyazaki/Hayao anime style, encoded as 8-bit RGB (3 channels, no transparency) and having the exact same pixel dimensions as `AnimeGANv3_gen03_input.jpg` (625x400).

## Runtime Interface

- Inputs: /workspace/input/AnimeGANv3_gen03_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/hayao_candidate_010.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
