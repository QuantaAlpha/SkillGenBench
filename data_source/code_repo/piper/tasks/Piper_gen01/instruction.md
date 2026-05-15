# Piper_gen01

## Task Description

Using the Piper library, create a WAV file at `/workspace/out/quoted_sentence.wav` by synthesizing speech for exactly one single sentence you must construct from the topic of `Piper_gen01_input.txt` (quantum computing) that includes both double quotes and a contraction with an apostrophe, plus at least one comma and one question mark; the sentence must be spoken exactly as written (including the quotes), and only that one sentence may be synthesized (do not read the whole file). The output must be a valid PCM WAV file (not empty, not silent) suitable for normal playback.

## Expected Output

One file: `/workspace/out/quoted_sentence.wav` (audio/wav). It must be a decodable WAV containing non-silent speech corresponding to exactly one synthesized sentence that includes both double quotes and an apostrophe contraction, with comma and question mark present in the text that was synthesized (not removed or altered).

## Runtime Interface

- Inputs: /workspace/input/Piper_gen01_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output//workspace/out/quoted_sentence.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
