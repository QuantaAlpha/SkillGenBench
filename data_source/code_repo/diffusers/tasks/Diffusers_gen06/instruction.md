# Diffusers_gen06

## Task Description

Using the Diffusers library, inpaint the provided landscape photo `Diffusers_gen06_input.jpg` by removing a single rectangular region and filling it with plausible sky consistent with the scene: create a binary mask image (white pixels mark the region to be replaced; black pixels mark the region to keep) that covers exactly the top-center area of the photo spanning from 20% to 80% of the image width and from 0% to 25% of the image height, then run text-guided inpainting with the prompt "clear blue sky with a few thin clouds, realistic, matching the lighting" and save a PNG named exactly `inpainted.png` that has the same pixel dimensions as the input image and alters only the masked region (everything outside the mask should remain unchanged except for negligible diffusion boundary effects).

## Expected Output

One file: `inpainted.png` (PNG), same width and height as `Diffusers_gen06_input.jpg` (2560x1920). The inpainted content must appear only within the specified rectangular masked region, with the unmasked region preserved.

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen06_input.jpg
- Output directory: /workspace/output
- Expected output file: /workspace/output/inpainted.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
