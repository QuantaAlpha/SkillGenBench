# Kokoro_gen01

## Task Description

Using the Kokoro library, synthesize American English speech (male voice) reading the contents of `Kokoro_gen01_input.txt`, then slow the speech to 0.8x speed and save the final result as a single mono WAV file at exactly 24000 Hz named `medical_imaging_male_0p8x.wav`.

## Expected Output

One audio artifact: `medical_imaging_male_0p8x.wav`, a valid mono WAV file with sample rate 24000 Hz containing non-silent synthesized male American English speech of the text from `Kokoro_gen01_input.txt`, time-stretched to 0.8x speed (i.e., longer duration than the un-slowed synthesis, not just a header/sample-rate trick).

## Runtime Interface

- Inputs: /workspace/input/Kokoro_gen01_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/medical_imaging_male_0p8x.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
