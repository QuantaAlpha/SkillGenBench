# SpeechBrain_gtb02

## Task Description

Using SpeechBrain, diarize /workspace/input/SpeechBrain_gtb02_input.mp3 by speaker and save each speaker's audio as separate files (e.g., output_01.wav and output_02.wav).

## Expected Output

Produce the required output artifact.

## Runtime Interface

- Inputs: /workspace/input/SpeechBrain_gtb02_input.mp3
- Output directory: /workspace/output
- Expected output file: /workspace/output/output_01.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
