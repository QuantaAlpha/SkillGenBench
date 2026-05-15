# CoquiTTS_gen01

## Task Description

Using the CoquiTTS library, synthesize spoken English audio from the full contents of `CoquiTTS_gen01_input.txt` (do not paraphrase or summarize), handling the passage as long-form text by splitting it into multiple chunks and stitching them back into one continuous narration. Save exactly one output WAV file named `deep_learning_narration.wav` that is mono, uncompressed PCM, uses the pretrained model's default sample rate, and contains no long silences or hard discontinuities at the chunk boundaries.

## Expected Output

One file: `deep_learning_narration.wav` (WAV container, mono, PCM). It should be a single continuous narration of the entire `CoquiTTS_gen01_input.txt` content, with audio duration consistent with reading the whole passage (not just a short prefix), and exported at the model-default sample rate (not arbitrarily resampled).

## Runtime Interface

- Inputs: /workspace/input/CoquiTTS_gen01_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/deep_learning_narration.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
