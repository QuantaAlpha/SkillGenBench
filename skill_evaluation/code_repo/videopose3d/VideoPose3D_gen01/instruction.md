# VideoPose3D_gen01

## Task Description

Using the VideoPose3D library, process the provided 2D keypoint sequence in strictly causal mode to generate a 3D pose estimation sequence suitable for real-time applications. The input contains 70 frames of 2D joint detections for a single person using the Human3.6M skeleton format. Export the lifted 3D poses as a JSON file where each frame from the input sequence has exactly one corresponding 3D pose prediction, preserving frame order and ensuring no future temporal context is used in any prediction. The output must contain an array with 70 entries, where each entry includes the frame index and the 3D coordinates for all 17 joints in the Human3.6M joint order.

## Expected Output

A JSON file containing a single top-level array with exactly 70 elements, one per input frame. Each element must include a frame index field and 3D joint coordinates for all 17 joints in the standard Human3.6M skeleton order (pelvis, right hip, right knee, right ankle, left hip, left knee, left ankle, spine, neck, head, head top, left shoulder, left elbow, left wrist, right shoulder, right elbow, right wrist). The coordinates should be in millimeters relative to the pelvis root joint, and the frame indices must match the input sequence order from 0 to 69.

## Runtime Interface

- Inputs: /workspace/input/VideoPose3D_gen01_input.npz
- Output directory: /workspace/output
- Expected output file: /workspace/output/causal_poses_3d.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
