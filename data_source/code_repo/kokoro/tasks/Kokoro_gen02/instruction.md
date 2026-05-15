# Kokoro_gen02

## Task Description

Using the Kokoro library, synthesize speech from the neuroscience text input with a British English male voice at 1.2 times normal speed, and save the result as british_neuroscience.wav. The output must be a valid WAV file sampled at 24000 Hz with the speech rendered at exactly 1.2x speed using a British English male voice profile.

## Expected Output

A WAV audio file named british_neuroscience.wav containing synthesized speech of the neuroscience text. The audio must use a British English male voice, be rendered at 1.2x speed (faster than normal), have a sample rate of 24000 Hz, be in mono format, and contain non-silent audio data corresponding to the full input text.

## Runtime Interface

- Inputs: /workspace/input/Kokoro_gen02_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/british_neuroscience.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
