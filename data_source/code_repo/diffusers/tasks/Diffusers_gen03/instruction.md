# Diffusers_gen03

## Task Description

Using the Diffusers library, inpaint `Diffusers_gen03_input.png` by removing a centered square region and filling it with content that matches the prompt: "a small golden butterfly brooch". Create the binary mask yourself as a 512x512 image where a centered 160x160 square is white (the area to be replaced) and everything else is black (preserve). Save a single PNG named exactly as specified, with the same 512x512 dimensions as the input, where the masked square is visibly changed while the unmasked area stays visually consistent with the original image.

## Expected Output

One PNG image file containing the inpainted result, exactly 512x512 pixels. The inpainted area must correspond to a centered 160x160 square (mask white region), and the unmasked region should remain largely unchanged relative to the input.

## Runtime Interface

- Inputs: /workspace/input/Diffusers_gen03_input.png
- Output directory: /workspace/output
- Expected output file: /workspace/output/inpainted_candidate_003.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
