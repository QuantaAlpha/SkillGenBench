# SoundFile_gen01

## Task Description

Using the SoundFile library, extract a segment from `SoundFile_gen01_input.wav` starting at 0.010 seconds and ending at 0.070 seconds (end time is exclusive), and save it as a new WAV named `segment.wav` such that the segment boundaries are sample-accurate, the output keeps the original samplerate and channel count unchanged, and no samples are dropped or duplicated within the extracted region.

## Expected Output

One file `segment.wav` in WAV format containing exactly the audio from 0.010s up to (but not including) 0.070s of `SoundFile_gen01_input.wav`, with the same samplerate and number of channels as the input, and a duration matching the requested interval within +/- 1 sample.

## Runtime Interface

- Inputs: /workspace/input/SoundFile_gen01_input.wav
- Output directory: /workspace/output
- Expected output file: /workspace/output/segment.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
