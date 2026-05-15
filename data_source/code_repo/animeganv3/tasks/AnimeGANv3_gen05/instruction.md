# AnimeGANv3_gen05

## Task Description

Using the AnimeGANv3 library, transform the provided landscape photograph `AnimeGANv3_gen05_input.jpg` into a Shinkai Makoto-like anime background style image, and save a single output image named exactly `shinkai_candidate_008.png` that preserves the original pixel dimensions (640x960) and uses standard 8-bit RGB PNG encoding (no alpha channel), with the stylization visibly applied (i.e., not identical to the input).

## Expected Output

One file: `shinkai_candidate_008.png` (PNG image). It must open as an RGB image with no alpha channel, have exact dimensions 640x960, and be a stylized (non-identical) version of `AnimeGANv3_gen05_input.jpg` consistent with an anime background look.

## Runtime Interface

- Inputs: /workspace/input/AnimeGANv3_gen05_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/shinkai_candidate_008.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
