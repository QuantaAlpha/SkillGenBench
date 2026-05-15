# VideoPose3D_gen04

## Task Description

Using the VideoPose3D library, run 3D pose lifting in causal (real-time) mode on the 2D keypoint sequence stored in `VideoPose3D_gen04_input.npz` and export a single JSON file named exactly as specified below that contains exactly 70 entries (one per input frame, no dropped or duplicated frames) in increasing frame index order. The JSON must have a top-level key `frames` whose value is an array of objects; each object must include `frame_index` (0-based), `joints` (an array of 17 joint objects in the Human3.6M order), and each joint object must include `id`, `name`, and `xyz` (a length-3 array of numbers). Additionally, the pose for every frame must be root-centered: the joint with `id` 0 must have `xyz` exactly `[0, 0, 0]` in every frame (within typical JSON float precision).

## Expected Output

One JSON file containing a top-level object with key `frames`, where `frames` has length 70 and each element is a per-frame 3D pose with 17 joints. Frame indices must run from 0 to 69 with no gaps, joint ordering must match the repository's Human3.6M 17-joint convention, and the root joint (id 0) must be centered at the origin for every frame.

## Runtime Interface

- Inputs: /workspace/input/VideoPose3D_gen04_input.npz
- Output directory: /workspace/output
- Expected output file: /workspace/output/causal_3d_pose.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
