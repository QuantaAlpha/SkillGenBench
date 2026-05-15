# CoquiTTS_gen03

## Task Description

Using the CoquiTTS library, synthesize Spanish speech from the text content provided in the input directory, ensuring proper Spanish pronunciation and intonation. The input contains a text file with Spanish dialogue that must be converted to audio using a multilingual model with correct language-specific processing. Save the synthesized audio as a WAV file with standard sample rate and mono channel configuration. The output must demonstrate native Spanish phoneme realization, including proper handling of Spanish-specific characters and punctuation conventions that differ from English text processing rules.

## Expected Output

A single WAV audio file containing Spanish synthesized speech with correct pronunciation of Spanish phonemes, proper prosody for Spanish intonation patterns, and accurate rendering of Spanish-specific orthographic features. The audio must be in standard WAV format with 22050 Hz sample rate, mono channel, and duration proportional to the input text length. The synthesis must reflect language-specific text normalization applied by the multilingual model rather than English default processing.

## Runtime Interface

- Inputs: /workspace/input/CoquiTTS_gen03_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/spanish_speech.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
