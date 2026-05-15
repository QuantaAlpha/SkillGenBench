# F5TTS_gen02

## Task Description

Using the F5TTS library, synthesize speech from the provided text file that contains numbers, abbreviations, and special characters. The text discusses philosophy of mind and includes references like "20th century" and abbreviated terms. Generate a WAV audio file at 24kHz sample rate where all numeric values are properly verbalized as natural speech, abbreviations are fully expanded into spoken words, and special characters are appropriately handled for fluent speech output. Use a reference audio sample with clear English pronunciation and ensure the synthesized output maintains natural prosody while correctly verbalizing all non-standard text elements. Save the final synthesized speech as a single WAV file.

## Expected Output

A WAV audio file at 24kHz sample rate containing synthesized speech of the philosophy text. The audio must demonstrate proper verbalization where numeric expressions like "20th" are spoken as "twentieth", any abbreviated terms are expanded to their full spoken forms, and the speech flows naturally without character-by-character pronunciation of digits or symbols. The file should be valid, non-silent, and contain the complete synthesized content with duration proportional to the input text length.

## Runtime Interface

- Inputs: /workspace/input/F5TTS_gen02_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/philosophy_speech.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
