# F5TTS_gen04

## Task Description

Using the F5TTS library, synthesize speech for the target text provided in the input directory using the reference audio sample and its transcription from the same directory. The reference audio captures a specific speaker's voice characteristics, and you must generate speech that matches this speaker's voice while speaking the new target text. Save the synthesized output as a WAV audio file that preserves the speaker identity from the reference sample. The output must be a single-channel audio file at the standard sample rate used by the library's pretrained models.

## Expected Output

A WAV format audio file containing synthesized speech that matches the reference speaker's voice characteristics while speaking the target generation text. The audio must be single-channel (mono) with a sample rate of exactly 24000 Hz. The file should contain the complete synthesized utterance corresponding to the target text, with duration appropriate to the text length and speaking rate inferred from the reference audio. The audio data must be properly formatted as a valid WAV file with standard PCM encoding.

## Runtime Interface

- Inputs: /workspace/input/F5TTS_gen04_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/synthesized_speech.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
