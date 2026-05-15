# CoquiTTS_gen02

## Task Description

Using the CoquiTTS library, synthesize English speech from the contents of `CoquiTTS_gen02_input.txt` (read the text as-is, but you may trim it to the first ~2-3 sentences to keep runtime short) and save the result as a single mono PCM WAV file named exactly as specified; the WAV must be at the TTS model's native sample rate (do not resample) and must contain clearly non-silent speech audio.

## Expected Output

One file: a valid RIFF/WAVE audio file containing spoken English corresponding to the chosen excerpt from `CoquiTTS_gen02_input.txt`, encoded as mono PCM, using the model-native sample rate (commonly 22050 Hz in this repo), and not silent or near-silent.

## Runtime Interface

- Inputs: /workspace/input/CoquiTTS_gen02_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/tts_quantum_excerpt.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
