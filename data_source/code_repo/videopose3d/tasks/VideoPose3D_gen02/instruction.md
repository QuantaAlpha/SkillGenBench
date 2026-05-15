# VideoPose3D_gen02

## Task Description

Using the VideoPose3D library, lift the 2D keypoint sequence in `VideoPose3D_gen02_input.npz` (40 frames, 17 Human3.6M joints, 1280x720) into a 3D pose sequence using the pretrained Human3.6M model, and save a single JSON file named exactly `pred_3d.json` containing one entry per frame in the original order; the JSON must have a top-level object with keys `frames`, `joint_names`, and `positions_3d`, where `frames` is an array of frame indices (length 40), `joint_names` is an array of 17 joint name strings in Human3.6M order, and `positions_3d` is a 40x17x3 nested array of numbers representing root-relative 3D joint coordinates in the repo's standard output convention (with the root joint at [0,0,0] for every frame).

## Expected Output

One file `pred_3d.json` (UTF-8 JSON) with a top-level object containing exactly `frames`, `joint_names`, and `positions_3d`. `frames` must be `[0,1,...,39]`, `joint_names` must list 17 Human3.6M joints in the repo-consistent order, and `positions_3d` must be a nested array shaped [40][17][3] with finite numeric values, root-relative such that the first joint (root) is exactly `[0, 0, 0]` for every frame.

## Runtime Interface

- Inputs: /workspace/input/VideoPose3D_gen02_input.npz
- Output directory: /workspace/output
- Expected output file: /workspace/output/pred_3d.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
