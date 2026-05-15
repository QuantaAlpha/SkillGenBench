# Remotion_gen01

## Task Description

Using the Remotion library, process the provided audio file to generate a waveform visualization output as an audio file that embeds the computed waveform amplitude data within the audio container's metadata structure. The output must be a valid audio file in WAV format that preserves the original audio content at 44.1kHz sample rate while including the waveform envelope data encoded according to the library's metadata schema. The waveform data should represent amplitude values sampled at regular intervals across the full duration of the audio, with each data point normalized to the range -1.0 to 1.0 and stored in the file's metadata chunks.

## Expected Output

A single WAV audio file containing the original audio from Remotion_gen01_input.ogg resampled to 44.1kHz, with waveform amplitude envelope data embedded in the file's metadata chunks. The metadata must include an array of normalized amplitude values representing the waveform visualization, sampled at consistent intervals across the audio duration, with each value in the range -1.0 to 1.0.

## Runtime Interface

- Inputs: /workspace/input/Remotion_gen01_input.ogg
- Output directory: /workspace/output
- Expected output file: /workspace/output/output.wav
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
