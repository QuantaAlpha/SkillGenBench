# Piper_gen02

## Task Description

Using the Piper library, synthesize a single spoken WAV file from the text in `Piper_gen02_input.txt` (read it as one paragraph, preserving sentence order), and save it as `/workspace/repos/Piper/deep_learning.wav`; also write `/workspace/repos/Piper/deep_learning.duration.json` containing exactly one JSON object with the key `duration_seconds` (a number) equal to the WAV’s decoded duration in seconds. The WAV must be valid, decodable PCM audio (not silent), and it must not be cut off mid-paragraph.

## Expected Output

One audio file `deep_learning.wav` (playable/decodable WAV) and one JSON file `deep_learning.duration.json` with the single key `duration_seconds`. The audio must contain speech for the full paragraph (no truncation), be non-silent, and the reported duration must match the decoded WAV duration.

## Runtime Interface

- Inputs: /workspace/input/Piper_gen02_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/deep_learning.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
