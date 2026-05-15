# Piper_gen03

## Task Description

Using the Piper library, generate a complete spoken audio file from the provided text document Piper_gen03_input.txt using an English voice model. The output must be saved as a standard PCM WAV file named deep_learning.wav. The synthesized audio must contain the full content of the input file without truncation, with proper phonemization and natural prosody. Ensure the output file is playable, has a valid WAV header with correct sample rate and channel configuration, and contains non-silent audio data corresponding to the complete text content.

## Expected Output

A single WAV audio file named deep_learning.wav containing the complete synthesized speech of the text from Piper_gen03_input.txt. The file must be a valid PCM WAV format with standard audio parameters (typically 22050 Hz sample rate, mono channel), contain non-silent audio data throughout, and have a duration consistent with the full text content being spoken at a natural pace (approximately 30-60 seconds for the Wikipedia extract length).

## Runtime Interface

- Inputs: /workspace/input/Piper_gen03_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/deep_learning.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
