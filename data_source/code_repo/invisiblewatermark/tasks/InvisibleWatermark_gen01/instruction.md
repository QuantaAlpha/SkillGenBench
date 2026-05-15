# InvisibleWatermark_gen01

## Task Description

Using the InvisibleWatermark library, embed the UUID watermark `2f4a1c7e-9b6d-4c3d-8d0a-1c9c2e6b5f10` into `InvisibleWatermark_gen01_input.jpg` as a 16-byte payload and save a visually identical watermarked image that preserves the original pixel dimensions exactly; name the output file `candidate_002_watermarked.jpg` and ensure that, when decoded with the same library, the extracted payload matches the original UUID (i.e., the exact same UUID value is recoverable).

## Expected Output

One JPEG image file named `candidate_002_watermarked.jpg` that opens successfully as a JPEG, has exactly the same width and height as `InvisibleWatermark_gen01_input.jpg`, and contains an embedded watermark that can be decoded to recover the same UUID value provided in the task.

## Runtime Interface

- Inputs: /workspace/input/InvisibleWatermark_gen01_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/candidate_002_watermarked.jpg
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
