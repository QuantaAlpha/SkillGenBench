# F5TTS_gen02

## Task Description

Using the F5TTS library, synthesize a single-speaker narration WAV from the content of `F5TTS_gen02_input.txt` (a Wikipedia extract on digital photography) and save it as one mono 24 kHz PCM WAV file named exactly `digital_photography_tts.wav`; ensure the spoken result is not truncated (cover the full text by chunking/concatenating as needed) and that obvious non-speech artifacts from document punctuation/markup are cleaned so the narration is continuous and listenable.

## Expected Output

One audio file `digital_photography_tts.wav` in WAV (PCM) format, mono, with a 24000 Hz sample rate, containing non-silent synthesized speech that narrates the full document content (allowing natural sentence-wise chunking, but delivered as one continuous WAV).

## Runtime Interface

- Inputs: /workspace/input/F5TTS_gen02_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/digital_photography_tts.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
