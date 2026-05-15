# F5TTS_gen04

## Task Description

Using the F5TTS library, synthesize a single spoken-audio rendition of the provided astronomy excerpt in `F5TTS_gen04_input.txt` by driving inference from a custom configuration file you create, and save the final result as one WAV file named exactly `synth.wav`. The output must be intelligible English speech of the full input text (do not truncate), encoded as PCM WAV at exactly 24,000 Hz sample rate, and it must be non-silent (audible energy throughout, not just a short blip).

## Expected Output

One file: `synth.wav` (PCM WAV), containing spoken audio for the full contents of `F5TTS_gen04_input.txt`, with a sample rate of exactly 24 kHz, and with clearly non-silent audio (not empty/near-zero waveform).

## Runtime Interface

- Inputs: /workspace/input/F5TTS_gen04_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/synth.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
