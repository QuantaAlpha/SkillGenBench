# VideoPose3D_gen03

## Task Description

Using the VideoPose3D library, lift the provided 2D keypoint sequence to a 3D pose sequence using the pretrained Human3.6M model and save the result as a single JSON file. The input file contains 100 frames of 2D keypoints for a single person in Human3.6M skeleton format. The output JSON must contain an array where each element represents one frame and includes the frame index (zero-based) and the 3D coordinates for all 17 joints. Each joint must be represented as a three-element array containing x, y, and z coordinates. The joints must appear in the exact order used by the model's internal representation, and coordinates must be in the repository's default output coordinate system. Ensure all 100 frames are processed and included in the output with no dropped or duplicated frames.

## Expected Output

A JSON file containing a single top-level array with exactly 100 elements, one per input frame. Each array element must be an object with two keys: "frame" (integer, zero-based frame index) and "joints" (array of exactly 17 three-element arrays, each containing numeric x, y, z coordinates). The joint order must match the Human3.6M skeleton's internal index sequence as used by the pretrained model (hip, right hip, right knee, right ankle, left hip, left knee, left ankle, spine, thorax, neck/nose, head, left shoulder, left elbow, left wrist, right shoulder, right elbow, right wrist). Coordinates must be in the repository's default hip-centered coordinate frame with millimeter-scale units.

## Runtime Interface

- Inputs: /workspace/input/VideoPose3D_gen03_input.npz
- Output directory: /workspace/output
- Expected output file: /workspace/output/pose_3d.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
