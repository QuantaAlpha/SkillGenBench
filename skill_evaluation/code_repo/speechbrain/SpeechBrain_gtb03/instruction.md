# SpeechBrain_gtb03

## Task Description

Using SpeechBrain, transcribe the speech in /workspace/input/SpeechBrain_gtb03_input.wav and save the transcript to transcription.txt.

## Expected Output

Produce the required output artifact.

## Runtime Interface

- Inputs: /workspace/input/SpeechBrain_gtb03_input.wav
- Output directory: /workspace/output
- Expected output file: /workspace/output/transcription.txt
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
