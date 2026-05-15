# VideoPose3D_gen01

## Task Description

Using the VideoPose3D library, load `VideoPose3D_gen01_input.npz` (a single-person 2D keypoint sequence) and run 3D pose lifting in causal (real-time) mode, then write a single JSON file that contains exactly one 3D pose for every input frame with no dropped or extra frames. The JSON must be an object with two keys: `joint_order` (an array of 17 joint name strings in the exact order used by the Human3.6M 17-joint skeleton in this repository) and `frames` (an array of length 80 where each element is an object with `frame_index` (0-based, consecutive) and `joints_3d` (a 17x3 array of numbers in the same order as `joint_order`)).

## Expected Output

One JSON file containing `joint_order` (17 entries) and `frames` (80 entries). Each `frames[i]` must have `frame_index == i`, and `joints_3d` must be a numeric 17x3 structure (no NaNs/nulls) representing the causal 3D prediction for that input frame, using the repository’s Human3.6M joint ordering.

## Runtime Interface

- Inputs: /workspace/input/VideoPose3D_gen01_input.npz
- Output directory: /workspace/output
- Expected output file: /workspace/output/causal_3d_poses.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
