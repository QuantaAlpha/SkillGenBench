# F5TTS_gen05

## Task Description

Using the F5TTS library, synthesize speech from the provided historical text about the development of science, which contains numerous dates, ordinal numbers, abbreviations, and special characters that require proper text normalization before synthesis. The text includes references like "3rd century", "c. 3000 BCE", and various abbreviated terms that must be converted to their spoken equivalents. Generate a WAV audio file at 24kHz sample rate where all numbers are properly verbalized as words, abbreviations are expanded to their full pronunciations, and special characters are handled according to standard English speech conventions. Use any available reference audio sample from the repository's example assets to establish voice characteristics for the synthesis.

## Expected Output

A WAV format audio file at 24kHz sample rate containing synthesized speech of the historical text. The audio must demonstrate proper verbalization of all numeric content, with dates spoken as full year numbers, ordinal numbers pronounced correctly, and abbreviations expanded to their spoken forms. The file should be non-silent, have a duration proportional to the input text length, contain valid audio data throughout, and exhibit consistent voice characteristics matching the reference audio used for synthesis.

## Runtime Interface

- Inputs: /workspace/input/F5TTS_gen05_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/synthesized_history.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
