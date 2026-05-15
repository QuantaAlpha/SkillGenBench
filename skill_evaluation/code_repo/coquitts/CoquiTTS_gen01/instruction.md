# CoquiTTS_gen01

## Task Description

Using the CoquiTTS library, clone the voice from the provided reference audio sample and generate new speech that says "The measured voltage was 3.14 volts at twenty-two point five degrees Celsius" in the cloned voice. The reference audio must be preprocessed to meet the model's requirements for duration and quality before voice cloning. Save the generated speech as a WAV audio file with the repository's default sample rate and mono channel configuration. The output must preserve the voice characteristics of the reference speaker while clearly articulating the technical content including the decimal values and measurement units.

## Expected Output

A WAV audio file containing synthesized speech in the cloned voice saying the specified technical sentence. The file must use the CoquiTTS default sample rate of 22050 Hz, be mono channel, have a duration between 4 and 8 seconds, and contain non-silent audio throughout. The voice characteristics must reflect successful voice cloning from a properly preprocessed reference sample, not the default model voice.

## Runtime Interface

- Inputs: /workspace/input/CoquiTTS_gen01_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/cloned_speech.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
