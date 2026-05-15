# VideoPose3D_gen02

## Task Description

Using the VideoPose3D library, perform 3D pose estimation on the provided 2D keypoint sequence in real-time causal mode and export the results as a JSON file. The input contains 130 frames of 2D keypoints for a single person in Human3.6M skeleton format. Your output must contain exactly 130 3D pose predictions, with each prediction corresponding to one input frame in sequential order. Each frame entry must include the frame index and the 3D coordinates for all 17 joints in the Human3.6M joint order. The JSON structure should have a top-level array where each element represents one frame with its index and joint coordinates in millimeters.

## Expected Output

A JSON file containing an array of exactly 130 elements, one per input frame. Each array element must include a frame index field and the 3D joint coordinates for all 17 joints in Human3.6M skeleton order. The coordinates should be in millimeters and represent the output of causal inference mode, which processes each frame independently without temporal lookahead. The frame indices must be sequential from 0 to 129, matching the input sequence length exactly with no dropped or padded frames.

## Runtime Interface

- Inputs: /workspace/input/VideoPose3D_gen02_input.npz
- Output directory: /workspace/output
- Expected output file: /workspace/output/causal_poses_3d.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
