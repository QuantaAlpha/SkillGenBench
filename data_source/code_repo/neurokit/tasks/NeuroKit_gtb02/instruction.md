# NeuroKit_gtb02

## Task Description

Using NeuroKit2, process the ECG data in /workspace/input/NeuroKit_gtb02_input.csv (sampling rate 150) and extract ECG_R_Peaks and ECG_P_Peaks. Save a CSV named ecg_peaks.csv where each column contains a list formatted as [value1, value2, ...].

## Expected Output

Produce the required output artifact.

## Runtime Interface

- Inputs: /workspace/input/NeuroKit_gtb02_input.csv
- Output directory: /workspace/output
- Expected output file: /workspace/output/ecg_peaks.csv
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
