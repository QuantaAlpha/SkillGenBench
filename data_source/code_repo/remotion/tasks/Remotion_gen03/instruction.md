# Remotion_gen03

## Task Description

Using the Remotion library, take `Remotion_gen03_input.ogg` and generate an audio-only "loudness meter track" as a mono WAV file where the amplitude encodes the perceived loudness of the source over time (quieter speech sections produce lower amplitude, louder sections higher amplitude), with the envelope aligned to the original audio timeline from the first to the last sample; export the result as standard PCM WAV and ensure the output duration matches the input audio duration exactly (no padding, no truncation), with no leading silence added beyond what already exists in the source.

## Expected Output

A single mono PCM WAV file containing the loudness-envelope audio derived from `Remotion_gen03_input.ogg`, time-aligned and equal in duration to the source audio, and clearly non-silent with amplitude varying over time in response to the narration dynamics.

## Runtime Interface

- Inputs: /workspace/input/Remotion_gen03_input.ogg
- Output directory: /workspace/output
- Expected output file: /workspace/output/loudness_envelope.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
