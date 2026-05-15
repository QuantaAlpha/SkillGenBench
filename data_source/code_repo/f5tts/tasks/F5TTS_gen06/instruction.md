# F5TTS_gen06

## Task Description

Using the F5TTS library, create a single WAV file that reads the full contents of `F5TTS_gen06_input.txt` as narrated speech in a cloned voice specified by a configuration file you provide (include the reference audio path and its exact transcription in that config, and ensure the synthesis uses that reference rather than a default voice). The final deliverable must be a mono 24,000 Hz PCM WAV and must contain continuous speech for the entire input text (not just the first sentence or a short excerpt), saved to the exact filename requested below.

## Expected Output

One audio artifact: a mono PCM WAV file at exactly 24,000 Hz sample rate containing synthesized narration of the entire `F5TTS_gen06_input.txt` text using a reference-conditioned (cloned) voice as specified via a custom configuration, with non-trivial duration (i.e., not a near-empty or truncated clip).

## Runtime Interface

- Inputs: /workspace/input/F5TTS_gen06_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/biodiversity_narration_24k_mono.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
