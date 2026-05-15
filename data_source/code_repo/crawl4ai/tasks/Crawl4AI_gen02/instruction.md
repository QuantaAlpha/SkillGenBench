# Crawl4AI_gen02

## Task Description

Using the Crawl4AI library, render the provided local HTML page and produce a single full-page screenshot as a PNG, captured with a 1920x1080 viewport; the image must include the entire page from top to bottom (not just the initially visible area), and it must be saved as exactly one PNG file.

## Expected Output

One PNG image file containing a full-page screenshot of the rendered `Crawl4AI_gen02_input.html` page, captured at a 1920x1080 viewport and extending to the full scroll height (so the output image height must be greater than 1080 unless the page is shorter), with no cropping to only the first screen.

## Runtime Interface

- Inputs: /workspace/input/Crawl4AI_gen02_input.html
- Output directory: /workspace/output
- Expected output file: /workspace/output/fullpage_1920x1080.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
