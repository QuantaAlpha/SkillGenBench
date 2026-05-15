# VideoPose3D_gen03

## Task Description

Using the VideoPose3D library, lift the 2D keypoint sequence in `VideoPose3D_gen03_input.npz` into a 3D pose sequence using the pretrained Human3.6M model, and save the result as a single JSON file named exactly as specified below. The JSON must be an object with a top-level key `frames` whose value is an array of length 100 (one entry per input frame, in order), where each frame entry is an object with keys: `frame_index` (0-based integer), `joints` (array of 17 joint objects in the repository's Human3.6M joint order), and each joint object has `id` (0-based integer), `name` (Human3.6M joint name), and `xyz` (array of three numbers). The 3D coordinates must be root-relative such that for every frame the root joint (pelvis) has `xyz` exactly `[0.0, 0.0, 0.0]`.

## Expected Output

One JSON file containing a root-centered 3D pose sequence for 100 frames. It must have exactly the keys `frames -> [ { frame_index, joints } ]`, with `joints` being exactly 17 entries per frame, each joint providing `id`, `name`, and `xyz` (3 numbers), using the VideoPose3D Human3.6M joint naming and ordering consistently across all frames; the pelvis/root joint must be exactly zero in every frame.

## Runtime Interface

- Inputs: /workspace/input/VideoPose3D_gen03_input.npz
- Output directory: /workspace/output
- Expected output file: /workspace/output/pose3d_candidate_007_h36m.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
