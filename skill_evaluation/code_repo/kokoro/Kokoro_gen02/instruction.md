# Kokoro_gen02

## Task Description

Using the Kokoro library, synthesize speech from the text in Kokoro_gen02_input.txt at 1.5 times normal speed and save the result as a WAV audio file. The output must be a single audio file containing the complete synthesized speech with the speed modification applied during synthesis. Use an appropriate English voice for the input text.

## Expected Output

A WAV format audio file containing synthesized speech of the psychology text from Kokoro_gen02_input.txt, generated at 1.5x speed. The audio should be faster than normal speech rate, with the speed adjustment applied during the synthesis process rather than as post-processing. The file must be valid WAV format with standard sample rate and contain audible speech content.

## Runtime Interface

- Inputs: /workspace/input/Kokoro_gen02_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/output.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
