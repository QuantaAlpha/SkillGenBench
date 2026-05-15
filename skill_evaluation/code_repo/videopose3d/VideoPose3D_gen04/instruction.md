# VideoPose3D_gen04

## Task Description

Using the VideoPose3D library, process the provided 2D keypoint sequence to generate a 3D pose estimation suitable for real-time applications where each output frame must correspond exactly to its input frame without temporal lookahead. The input contains 110 frames of 2D joint detections in Human3.6M skeleton format. Export the resulting 3D pose sequence as a JSON file where each entry represents one frame's 3D joint coordinates in millimeters, preserving the exact frame count and order from the input. The output must contain exactly 110 frames, each with 17 joints specified as xyz coordinates, and must include frame indices starting from zero. Use the pretrained Human3.6M model for lifting 2D keypoints to 3D poses.

## Expected Output

A JSON file containing an array of exactly 110 frame objects, each representing one frame's 3D pose estimation. Each frame object must include a frame index field and a joints array with 17 elements, where each joint is represented as a three-element array of xyz coordinates in millimeters. The frame indices must run sequentially from 0 to 109 without gaps. The joint order must follow the Human3.6M skeleton convention with hip at index 0. The output must demonstrate strict frame-by-frame correspondence with the input, confirming that causal inference mode was used.

## Runtime Interface

- Inputs: /workspace/input/VideoPose3D_gen04_input.npz
- Output directory: /workspace/output
- Expected output file: /workspace/output/causal_pose_3d.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
