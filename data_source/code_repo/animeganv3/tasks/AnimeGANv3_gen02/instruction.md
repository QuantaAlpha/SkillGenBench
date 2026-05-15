# AnimeGANv3_gen02

## Task Description

Using the AnimeGANv3 library, transform the provided historical railway-station landscape photo into a Shinkai Makoto-like anime style while preserving the original image dimensions exactly, and save the final stylized result as a single PNG file named exactly as specified; the output must be a normal viewable 8-bit color image (not a normalized tensor dump) with correct colors (no channel-swapped tint) and the same width and height as the input.

## Expected Output

One file: a PNG image containing the anime-stylized version of `AnimeGANv3_gen02_input.jpg`, with dimensions exactly 1587x1004, encoded as a standard 8-bit per channel RGB image (no washed-out/low-contrast normalization artifacts and no obvious BGR/RGB channel swap tint).

## Runtime Interface

- Inputs: /workspace/input/AnimeGANv3_gen02_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/shinkai_candidate_009.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
