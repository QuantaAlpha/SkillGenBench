# Librosa_gen01

## Task Description

Using the Librosa library, trim the silence from the beginning and end of `Librosa_gen01_input.wav` using Librosa's default silence-trimming behavior, and save the trimmed result as a mono PCM WAV file at the original sample rate (do not resample). Write exactly one output file named `candidate_015_trimmed.wav`.

## Expected Output

A single audio file `candidate_015_trimmed.wav` in WAV format containing the input audio with leading and trailing silence removed using Librosa defaults; it must remain mono and keep the original sample rate, and it must be non-silent and shorter than the original file.

## Runtime Interface

- Inputs: /workspace/input/Librosa_gen01_input.wav
- Output directory: /workspace/output
- Expected output file: /workspace/output/candidate_015_trimmed.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
