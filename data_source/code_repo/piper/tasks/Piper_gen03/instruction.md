# Piper_gen03

## Task Description

Using the Piper library, synthesize speech from the entire contents of `Piper_gen03_input.txt` (read from the file, not pasted or rewritten) using any single English Piper ONNX voice available in `/workspace/repos/Piper`, and save exactly one PCM WAV file named `planning.wav` in the working directory; the audio must contain the complete file content in order (no summarization and no truncation), be non-silent, and be a standard decodable WAV suitable for playback.

## Expected Output

One file: `planning.wav`, a valid decodable PCM WAV containing spoken audio for the full `Piper_gen03_input.txt` content (in order), non-silent, and not cut off mid-sentence or mid-paragraph.

## Runtime Interface

- Inputs: /workspace/input/Piper_gen03_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/planning.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
