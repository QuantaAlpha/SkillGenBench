# Librosa_gen03

## Task Description

Using the Librosa library, load the audio represented by the provided `Librosa_gen03_input` asset, apply silence trimming to remove silence from both the beginning and end using Librosa's default trimming behavior, and save the result as a mono 32-bit float WAV file named exactly `trimmed.wav` (preserve the correct sample rate in the saved file; do not time-stretch or resample except as required by the load/save process).

## Expected Output

One audio file: `trimmed.wav` (WAV container, mono, 32-bit float PCM) containing the input audio with leading and trailing silence removed according to Librosa's default trim settings, with a valid non-zero duration and non-silent content.

## Runtime Interface

- Inputs: /workspace/input/Librosa_gen03_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/trimmed.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
