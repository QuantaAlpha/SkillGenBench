# NeuroKit_gen01

## Task Description

Using the NeuroKit library, read `NeuroKit_gen01_input.csv` as a 500 Hz ECG recording and generate a single PNG figure with one panel showing the cleaned ECG signal plotted against time in seconds (0 to the recording duration), with detected R-peaks overlaid as clearly visible point markers at the correct time locations; include axis labels where the x-axis label is exactly `Time (s)` and the y-axis label contains `ECG`, and save the result as a PNG file.

## Expected Output

One image file (PNG) that opens successfully and contains a line plot of the cleaned ECG versus time in seconds, with a visible set of R-peak markers overlaid on the trace at the correct horizontal positions; the x-axis label must be exactly `Time (s)` and the y-axis label must include the text `ECG`.

## Runtime Interface

- Inputs: /workspace/input/NeuroKit_gen01_input.csv
- Output directory: /workspace/output
- Expected output file: /workspace/output/ecg_clean_with_rpeaks.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
