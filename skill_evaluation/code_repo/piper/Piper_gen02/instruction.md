# Piper_gen02

## Task Description

Using the Piper library, synthesize speech from the provided text file containing technical terminology with non-ASCII characters. The text includes words with diacritics and accented letters that require proper pronunciation. Generate a WAV audio file that correctly pronounces all characters including accented ones. The output must be a valid PCM WAV file saved as quantum_speech.wav with standard 22050 Hz sample rate and must contain audible speech throughout its duration without silence or garbled segments.

## Expected Output

A single WAV audio file named quantum_speech.wav containing synthesized speech of the input text. The file must be a valid PCM WAV format with 22050 Hz sample rate, mono or stereo channels, and must contain continuous audible speech that properly pronounces all characters including any diacritics or accented letters present in the source text. The audio duration should be proportional to the text length (approximately 2-4 seconds per sentence) and must not contain extended silence or corrupted segments.

## Runtime Interface

- Inputs: /workspace/input/Piper_gen02_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/quantum_speech.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
