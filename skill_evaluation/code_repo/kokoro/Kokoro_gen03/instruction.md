# Kokoro_gen03

## Task Description

Using the Kokoro library, synthesize speech from the text in Kokoro_gen03_input.txt at 1.5 times normal speed and save the time-compressed audio output as a WAV file. The output must be a single audio file containing the entire text passage spoken at accelerated speed, generated directly through the synthesis pipeline with the speed modification applied during generation. Use a female English voice for the synthesis.

## Expected Output

A single WAV audio file containing synthesized speech of the architecture text from Kokoro_gen03_input.txt, spoken at 1.5x normal speed. The audio must be generated with speed acceleration applied during synthesis, resulting in a time-compressed output with a duration approximately 67% of normal-speed synthesis. The file must use standard WAV format with valid audio data throughout.

## Runtime Interface

- Inputs: /workspace/input/Kokoro_gen03_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/output.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
