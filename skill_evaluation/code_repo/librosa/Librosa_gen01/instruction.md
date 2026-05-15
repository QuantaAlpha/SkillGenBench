# Librosa_gen01

## Task Description

Using the Librosa library, detect all beat positions in the audio data stored in Librosa_gen01_input.npy and output their timestamps in seconds as a JSON array. The NPY file contains audio samples that should be processed at a sample rate of 22050 Hz. Save the resulting timestamps as a JSON array of floating-point numbers representing the time in seconds of each detected beat, sorted in ascending order. Write the output to beats.json with the array stored under the key "beat_times".

## Expected Output

A JSON file named beats.json containing a single key "beat_times" whose value is an array of floating-point numbers. Each number represents the timestamp in seconds of a detected beat, computed by converting beat frame indices to time using the standard hop length. The timestamps must be sorted in ascending chronological order and formatted as a valid JSON array with floating-point precision.

## Runtime Interface

- Inputs: /workspace/input/Librosa_gen01_input.npy
- Output directory: /workspace/output
- Expected output file: /workspace/output/beats.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
