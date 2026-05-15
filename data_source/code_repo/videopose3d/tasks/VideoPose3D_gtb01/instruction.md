# VideoPose3D_gtb01

## Task Description

Using the VideoPose3D repository, generate 3D human pose estimates from the 2D keypoints in /workspace/input/VideoPose3D_gtb01_input.npz and save the output as pose3d_output.npz.

## Expected Output

Produce the required output artifact.

## Runtime Interface

- Inputs: /workspace/input/VideoPose3D_gtb01_input.npz
- Output directory: /workspace/output
- Expected output file: /workspace/output/pose3d_output.npz
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
