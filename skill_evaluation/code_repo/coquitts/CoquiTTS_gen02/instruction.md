# CoquiTTS_gen02

## Task Description

Using the CoquiTTS library, synthesize speech from the text in CoquiTTS_gen02_input.txt and save the result as a WAV audio file. The input text contains a public transit delay announcement with quotation marks and special punctuation that must be properly handled during synthesis. Generate clear, natural-sounding speech using a single-speaker English voice model. The output must be a mono channel WAV file at 22050 Hz sample rate, which is the standard configuration for single-speaker English models in this repository. Ensure all punctuation in the source text is correctly normalized so the synthesized speech sounds natural without pronunciation artifacts.

## Expected Output

A mono channel WAV audio file at 22050 Hz sample rate containing synthesized speech of the transit announcement text. The audio must be non-silent with a duration proportional to the input text length (approximately 10-20 seconds for a typical announcement). The file must use standard WAV format with 16-bit PCM encoding. The synthesized speech should reflect proper handling of quotation marks and punctuation from the source text, with natural prosody and no synthesis artifacts caused by unnormalized special characters.

## Runtime Interface

- Inputs: /workspace/input/CoquiTTS_gen02_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/announcement.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
