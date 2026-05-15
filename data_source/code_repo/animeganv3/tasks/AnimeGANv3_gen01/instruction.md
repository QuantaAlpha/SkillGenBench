# AnimeGANv3_gen01

## Task Description

Using the AnimeGANv3 library, transform the provided photo `AnimeGANv3_gen01_input.jpg` into an anime-style image (Makoto Shinkai-like look) while preserving the original pixel dimensions exactly, and save the final result as a PNG named `shinkai_candidate_002.png` (RGB, no alpha); the output must be a properly post-processed viewable image (not a raw tensor dump) with correct color channel handling so skin tones and foliage do not appear globally tinted.

## Expected Output

One file named `shinkai_candidate_002.png`, in PNG format, that opens as a standard 3-channel RGB image with the exact same width and height as `AnimeGANv3_gen01_input.jpg` (1275x925) and shows an anime-style rendition with sane color statistics (no global purple/green tint or extreme clipping indicative of missing de-normalization/channel swap).

## Runtime Interface

- Inputs: /workspace/input/AnimeGANv3_gen01_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/shinkai_candidate_002.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
