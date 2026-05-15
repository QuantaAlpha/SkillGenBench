# Crawl4AI_gen02

## Task Description

Using the Crawl4AI library, capture a full-page screenshot of the provided Wikipedia machine learning article HTML file at a viewport size of 1920x1080 pixels and save it as a PNG image. The screenshot must capture the entire scrollable page content, not just the visible viewport area. Load the HTML file from the local filesystem and ensure the viewport dimensions are properly configured before capture. Save the resulting screenshot to a file named machine_learning_screenshot.png in the current working directory.

## Expected Output

A PNG image file named machine_learning_screenshot.png containing a full-page screenshot of the Wikipedia machine learning article. The image must be captured at a 1920-pixel viewport width and should contain the complete rendered page including all sections on supervised and unsupervised learning that extend beyond the initial 1080-pixel viewport height. The PNG file must be a valid image format that can be opened by standard image viewers and should preserve the full vertical extent of the article content.

## Runtime Interface

- Inputs: /workspace/input/Crawl4AI_gen02_input.html
- Output directory: /workspace/output
- Expected output file: /workspace/output/machine_learning_screenshot.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
