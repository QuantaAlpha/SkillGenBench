# NeuroKit_gen01

## Task Description

Using the NeuroKit library, process the EDA signal from the provided CSV file and produce a PNG visualization that shows the complete decomposition of the electrodermal activity into its tonic and phasic components with identified skin conductance response peaks. The input file contains an EDA column sampled at 1000 Hz. The output must be a multi-panel figure saved as a PNG file showing four vertically stacked subplots: the raw EDA signal, the tonic component (slow-varying baseline), the phasic component (fast-varying responses), and the phasic component again with SCR peak markers overlaid. All panels must share the same time axis in seconds, include proper axis labels, and display a clear legend identifying each component. The figure must use the library's standard processing workflow to ensure physiologically valid decomposition and peak detection.

## Expected Output

A PNG image file containing a four-panel vertical layout visualization. The top panel displays the raw EDA signal, the second panel shows the extracted tonic (SCL) component, the third panel shows the phasic (SCR) component, and the bottom panel shows the phasic component with detected SCR peaks marked as vertical lines or scatter points. All panels must be time-aligned with the x-axis showing time in seconds, y-axes labeled with appropriate units (microsiemens), and each trace clearly labeled. The decomposition must use the library's validated cvxEDA method, and peaks must be detected using the library's physiological criteria applied to the phasic component.

## Runtime Interface

- Inputs: /workspace/input/NeuroKit_gen01_input.csv
- Output directory: /workspace/output
- Expected output file: /workspace/output/eda_decomposition.png
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
