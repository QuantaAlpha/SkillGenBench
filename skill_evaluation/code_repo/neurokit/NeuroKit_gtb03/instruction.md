# NeuroKit_gtb03

## Task Description

Using NeuroKit2, analyze the EOG data in /workspace/input/NeuroKit_gtb03_input.csv and extract Mean_Respiratory_Rate_BPM, Peak_Times_Seconds, and Number_of_Peaks. Save a CSV named eog_metrics.csv where each column contains a list formatted as [value1, value2, ...].

## Expected Output

Produce the required output artifact.

## Runtime Interface

- Inputs: /workspace/input/NeuroKit_gtb03_input.csv
- Output directory: /workspace/output
- Expected output file: /workspace/output/eog_metrics.csv
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
