# SoundFile_gen01

## Task Description

Using the SoundFile library, extract a precise segment from SoundFile_gen01_input.wav starting at 0.05 seconds and ending at 0.15 seconds, and save it as a 16-bit PCM WAV file named segment.wav. The extracted segment must be sample-accurate, meaning the duration must exactly match the requested 0.10-second window when computed at the input file's sample rate, with no missing or extra samples at the boundaries. Preserve the original sample rate and channel configuration of the input file.

## Expected Output

A WAV file named segment.wav containing exactly 0.10 seconds of audio extracted from SoundFile_gen01_input.wav, starting at the 0.05-second mark. The file must be 16-bit PCM format, maintain the original 44100 Hz sample rate and 2-channel configuration, and contain exactly 4410 frames (0.10 seconds × 44100 Hz), demonstrating sample-accurate extraction with proper frame-based indexing.

## Runtime Interface

- Inputs: /workspace/input/SoundFile_gen01_input.wav
- Output directory: /workspace/output
- Expected output file: /workspace/output/segment.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
