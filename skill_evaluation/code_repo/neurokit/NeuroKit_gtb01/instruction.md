# NeuroKit_gtb01

## Task Description

Using NeuroKit2, process the EDA time-series in /workspace/input/NeuroKit_gtb01_input.csv and compute summary metrics including mean SCR amplitude, total SCR count, and tonic level standard deviation. Save the final metrics table to eda_scr_metrics.csv.

## Expected Output

Produce the required output artifact.

## Runtime Interface

- Inputs: /workspace/input/NeuroKit_gtb01_input.csv
- Output directory: /workspace/output
- Expected output file: /workspace/output/eda_scr_metrics.csv
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
