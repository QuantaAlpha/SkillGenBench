# F5TTS_gen06

## Task Description

Using the F5TTS library, synthesize speech from the provided text about digital photography using Sway Sampling inference strategy to produce enhanced quality output. Use any available reference audio sample from the repository's example assets along with its corresponding transcription as the voice reference. Generate the target speech with Sway Sampling enabled to improve output quality over standard sampling methods. Save the synthesized audio as a WAV file at 24kHz sample rate with the standard single-channel format. The output must be generated using the Sway Sampling strategy rather than default sampling to achieve the quality enhancement characteristic of this inference approach.

## Expected Output

A WAV audio file at 24kHz sample rate containing synthesized speech of the digital photography text. The audio must be generated using Sway Sampling inference configuration, which produces characteristic quality improvements in prosody and naturalness compared to standard sampling. The file should contain clear, non-silent audio spanning the full duration needed to speak the input text, with proper WAV format headers and single-channel audio data.

## Runtime Interface

- Inputs: /workspace/input/F5TTS_gen06_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/synthesized_sway.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
