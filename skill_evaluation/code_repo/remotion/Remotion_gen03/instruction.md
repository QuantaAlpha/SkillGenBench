# Remotion_gen03

## Task Description

Using the Remotion library, analyze the provided audio file and generate a stereo audio output where the left channel contains the original audio and the right channel contains a loudness meter signal that represents the perceived intensity over time. The loudness meter channel must be frame-aligned with the original audio, normalized to peak at -3dB LUFS, and encoded as a continuous audio waveform that reflects the dynamic range of the source material. The output must be a WAV file with 48kHz sample rate, 16-bit depth, and duration exactly matching the input audio.

## Expected Output

A stereo WAV audio file at 48kHz sample rate and 16-bit depth. The left channel contains the original audio from the input file. The right channel contains a synthesized loudness meter signal that is frame-aligned with the left channel, normalized to peak at -3dB LUFS, and represents the audio's perceived intensity as a continuous waveform. The file duration must match the input audio duration within 10 milliseconds.

## Runtime Interface

- Inputs: /workspace/input/Remotion_gen03_input.ogg
- Output directory: /workspace/output
- Expected output file: /workspace/output/loudness_meter.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
