# Remotion_gen01

## Task Description

Using the Remotion library, generate an audio-only loudness-meter track from `Remotion_gen01_input.wav` by rendering a mono PCM WAV file named `loudness_meter.wav` (48kHz) whose amplitude represents the perceived loudness of the input over time (i.e., it should be clearly non-silent when the source has sound and near-zero during the source silence), with total duration matching the input audio duration and no leading/trailing padding; the middle 3 seconds that are absolute silence in the source must remain effectively silent in the output as well.

## Expected Output

A single file `loudness_meter.wav`: mono, 48,000 Hz, PCM (uncompressed) WAV, ~5.0 seconds long, containing an audible (or at least non-zero) loudness-envelope signal during the non-silent parts of the source and effectively silent signal during the source’s 3-second absolute-silence region, with no extra padding.

## Runtime Interface

- Inputs: /workspace/input/Remotion_gen01_input.wav
- Output directory: /workspace/output
- Expected output file: /workspace/output/loudness_meter.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
