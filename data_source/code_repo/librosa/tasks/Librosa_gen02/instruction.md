# Librosa_gen02

## Task Description

Using the Librosa library, take `Librosa_gen02_input.npy` (a saved CQT magnitude representation) and reconstruct a time-domain mono waveform from it using a CQT-appropriate fast Griffin-Lim phase reconstruction, then pitch-shift the reconstructed audio up by exactly +3 semitones without changing its duration, and save the final result as a 16-bit PCM mono WAV file named exactly `pitched.wav`.

## Expected Output

One audio file `pitched.wav` in WAV format (PCM_16), mono, containing non-silent reconstructed audio that has been pitch-shifted upward by 3 semitones while keeping the same duration as the reconstructed (pre-shift) waveform.

## Runtime Interface

- Inputs: /workspace/input/Librosa_gen02_input.npy
- Output directory: /workspace/output
- Expected output file: /workspace/output/pitched.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
