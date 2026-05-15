# F5TTS_gen01

## Task Description

Using the F5TTS library, generate a short zero-shot voice-cloned narration using the speaker in `F5TTS_gen01_input` by conditioning on BOTH the provided reference WAV and its matching reference transcript text from that same input folder, then synthesize the following target text: "Please leave a message after the tone, including your name, number, and the best time to call you back." Save exactly one output file as a mono WAV at 24,000 Hz sample rate.

## Expected Output

One audio artifact: a single mono PCM WAV file (`.wav`) containing the synthesized speech of the provided target sentence, produced via zero-shot conditioning on the `F5TTS_gen01_input` reference audio + its transcript, and encoded at exactly 24,000 Hz.

## Runtime Interface

- Inputs: /workspace/input/F5TTS_gen01_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/synthesized_candidate_014.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
