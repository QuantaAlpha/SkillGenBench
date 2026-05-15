# F5TTS_gen01

## Task Description

Using the F5TTS library, synthesize speech from the provided inventory instruction text using the reference audio sample as the voice template. The inventory text contains product codes with numbers, abbreviations, and alphanumeric identifiers that must be properly verbalized in the output audio. Generate a WAV audio file at 24kHz sample rate where all numeric values are spoken as words, abbreviations are fully expanded, and alphanumeric codes are clearly articulated. The output must match the reference speaker's voice characteristics and produce natural-sounding speech that correctly verbalizes every element including numbers like "123" as "one hundred twenty three" and abbreviations like "Dr." as "Doctor". Save the synthesized audio as a single WAV file.

## Expected Output

A WAV audio file at 24kHz sample rate containing synthesized speech that verbalizes the inventory instruction text with all numbers converted to spoken words, abbreviations fully expanded, and alphanumeric product codes clearly articulated. The audio must match the reference speaker's voice characteristics, have a duration appropriate for the text length, contain non-silent audio content, and demonstrate proper text normalization where numeric and abbreviated elements are spoken naturally rather than skipped or garbled.

## Runtime Interface

- Inputs: /workspace/input/F5TTS_gen01_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/inventory_speech.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
