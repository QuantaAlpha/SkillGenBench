# Librosa_gen02

## Task Description

Using the Librosa library, pitch-shift the provided audio file upward by exactly 3 semitones without altering its duration. The output must be a WAV file that preserves the original sample rate of 22050 Hz and maintains the same temporal length as the input while shifting all frequency content up by precisely 3 semitones. The pitch shift must use proper phase vocoder techniques to avoid time-domain artifacts, and the resulting audio must maintain phase coherence throughout the transformation. Save the pitch-shifted result as a standard WAV file with the same number of channels as the input.

## Expected Output

A WAV audio file at 22050 Hz sample rate containing the pitch-shifted version of the input audio. The file must have identical duration to the input (approximately 1.0 seconds), maintain mono channel configuration, and exhibit a frequency shift of exactly 3 semitones upward (a multiplicative factor of 2^(3/12) ≈ 1.189). The audio waveform must show no duration change, no silence padding, and proper phase continuity without clicking or discontinuity artifacts that would indicate improper STFT windowing.

## Runtime Interface

- Inputs: /workspace/input/Librosa_gen02_input.wav
- Output directory: /workspace/output
- Expected output file: /workspace/output/pitch_shifted.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
