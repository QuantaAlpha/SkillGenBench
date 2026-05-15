# Kokoro_gen03

## Task Description

Using the Kokoro library, convert the neuroscience text into Spanish speech audio at half the normal speaking rate using a male voice, and save the result as spanish_slow.wav. The output must be a valid WAV file with 24000 Hz sample rate, containing Spanish-language speech that plays at 0.5x speed (twice as long as normal speed would produce).

## Expected Output

A WAV audio file named spanish_slow.wav containing Spanish-language speech synthesized from the input text. The audio must use a 24000 Hz sample rate, feature a male Spanish voice, and play at half speed (0.5x), resulting in a duration approximately twice as long as normal-speed synthesis would produce. The file must be a valid WAV format with non-silent audio content.

## Runtime Interface

- Inputs: /workspace/input/Kokoro_gen03_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/spanish_slow.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
