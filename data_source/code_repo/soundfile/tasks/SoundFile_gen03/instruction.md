# SoundFile_gen03

## Task Description

Using the SoundFile library, convert the provided stereo or mono audio file to mono by averaging all channels together, then write the result as a WAV file that preserves the original sample rate and PCM encoding subtype. If the input is already mono, output it unchanged with the same encoding. The output must be a single-channel WAV file with identical duration to the input, maintaining the exact bit depth and sample format of the source file.

## Expected Output

A mono WAV file named output.wav with one channel, the same sample rate as SoundFile_gen03_input.wav (44100 Hz), identical duration, and the same PCM subtype encoding as the original file. The audio data must represent the channel-averaged content if the input had multiple channels, or an exact copy if the input was already mono.

## Runtime Interface

- Inputs: /workspace/input/SoundFile_gen03_input.wav
- Output directory: /workspace/output
- Expected output file: /workspace/output/output.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
