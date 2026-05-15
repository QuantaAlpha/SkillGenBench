# CoquiTTS_gen03

## Task Description

Using the CoquiTTS library, synthesize English speech from the full contents of `CoquiTTS_gen03_input.txt` and save it as a single WAV file named `candidate_008_tts.wav` in mono, uncompressed PCM, using the model/output audio's native sample rate (do not force a fixed rate). Use a standard, single-speaker English TTS model available through CoquiTTS, and keep the spoken content in the same order as the input text (no summarization or paraphrasing).

## Expected Output

One audio artifact: `candidate_008_tts.wav`, a readable mono PCM WAV containing non-silent synthesized speech for the text in `CoquiTTS_gen03_input.txt`, written at the native sample rate produced by the chosen CoquiTTS model (i.e., the WAV header sample rate must match the model output rate used to generate the waveform).

## Runtime Interface

- Inputs: /workspace/input/CoquiTTS_gen03_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/candidate_008_tts.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
