# InvisibleWatermark_gen01

## Task Description

Using the InvisibleWatermark library, embed the text message "benchmark_watermark_2024" into the provided image and save the result as a JPEG file compressed at quality 85. The watermark must survive the JPEG compression process and be recoverable from the output file. Ensure the embedded watermark can be extracted and verified to exactly match the original text message after compression.

## Expected Output

A JPEG image file compressed at quality level 85 containing an invisible watermark that encodes the text message "benchmark_watermark_2024". The watermark must be embedded in a way that allows exact recovery of the original text after JPEG compression, with the extracted bytes decoding to the identical input string.

## Runtime Interface

- Inputs: /workspace/input/InvisibleWatermark_gen01_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/watermarked_output.jpg
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
