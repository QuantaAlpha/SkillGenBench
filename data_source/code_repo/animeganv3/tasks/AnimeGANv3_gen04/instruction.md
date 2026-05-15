# AnimeGANv3_gen04

## Task Description

Using the AnimeGANv3 library, transform `AnimeGANv3_gen04_input.jpg` into a Shinkai Makoto style anime background image and save it as a single PNG file that preserves the original image dimensions exactly (no cropping, padding, or resizing in the final output); the output must be a standard 8-bit per channel RGB PNG suitable for normal image viewers.

## Expected Output

One file: a PNG image containing the anime-stylized version of `AnimeGANv3_gen04_input.jpg`, with exactly the same width and height as the input (1280x1024), encoded as 8-bit RGB (no alpha channel required), and visually consistent with AnimeGANv3-style postprocessing (no inverted colors or obvious channel swap artifacts).

## Runtime Interface

- Inputs: /workspace/input/AnimeGANv3_gen04_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/shinkai_candidate_006.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
