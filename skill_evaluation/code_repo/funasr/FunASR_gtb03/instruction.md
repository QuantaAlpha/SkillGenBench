# FunASR_gtb03

## Task Description

Using FunASR, transcribe the speech in /workspace/input/FunASR_gtb03_input.wav with punctuation and save the transcript to transcription_punctuated.txt.

## Expected Output

Produce the required output artifact.

## Runtime Interface

- Inputs: /workspace/input/FunASR_gtb03_input.wav
- Output directory: /workspace/output
- Expected output file: /workspace/output/transcription_punctuated.txt
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
