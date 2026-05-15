# Librosa_gen03

## Task Description

Using the Librosa library, detect all onset times in the provided audio material where new musical events begin and output the results as a JSON array of timestamps in seconds. Each timestamp should be a floating-point number representing the exact time in seconds from the start of the audio where an onset occurs. The output must be saved as a JSON file containing a single array with timestamps sorted in ascending order, with each value rounded to three decimal places.

## Expected Output

A JSON file containing a single array of floating-point numbers representing onset timestamps in seconds. Each timestamp indicates when a new musical event begins in the audio. The array must be sorted in ascending chronological order, with all values formatted as floating-point numbers rounded to exactly three decimal places.

## Runtime Interface

- Inputs: /workspace/input/Librosa_gen03_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/onsets.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
