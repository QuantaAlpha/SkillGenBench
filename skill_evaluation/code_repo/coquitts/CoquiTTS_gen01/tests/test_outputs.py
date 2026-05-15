#!/usr/bin/env python3
"""
CLI validation script for CoquiTTS_gen01 task.
Validates that the output audio meets technical specifications and demonstrates
proper preprocessing of reference audio for voice cloning.
"""

import argparse
import json
import sys
import wave
import numpy as np
from pathlib import Path


def validate_audio(output_path: Path, thresholds: dict) -> tuple[bool, bool, str]:
    """
    Validate the output audio file against specifications.
    
    Returns:
        (process_success, result_success, comments)
    """
    comments = []
    
    # Check 1: File exists
    if not output_path.exists():
        return True, False, "Output file does not exist"
    
    # Check 2: Valid WAV format - can be opened
    try:
        with wave.open(str(output_path), 'rb') as wav_file:
            # Get audio parameters
            n_channels = wav_file.getnchannels()
            sample_width = wav_file.getsampwidth()
            framerate = wav_file.getframerate()
            n_frames = wav_file.getnframes()
            
            # Read audio data
            audio_data = wav_file.readframes(n_frames)
            
    except Exception as e:
        return True, False, f"Failed to open or read WAV file: {str(e)}"
    
    comments.append("✓ Valid WAV format")
    
    # Check 3: Sample rate must be exactly 22050 Hz
    expected_sample_rate = thresholds.get("sample_rate", 22050)
    if framerate != expected_sample_rate:
        return True, False, f"Sample rate is {framerate} Hz, expected {expected_sample_rate} Hz"
    comments.append(f"✓ Sample rate: {framerate} Hz")
    
    # Check 4: Must be mono (1 channel)
    expected_channels = thresholds.get("channels", 1)
    if n_channels != expected_channels:
        return True, False, f"Audio has {n_channels} channel(s), expected {expected_channels} (mono)"
    comments.append(f"✓ Mono channel")
    
    # Check 5: Duration must be between 4 and 8 seconds
    duration = n_frames / framerate
    duration_min = thresholds.get("duration_min", 4.0)
    duration_max = thresholds.get("duration_max", 8.0)
    
    if duration < duration_min or duration > duration_max:
        return True, False, f"Duration is {duration:.2f}s, expected between {duration_min}s and {duration_max}s"
    comments.append(f"✓ Duration: {duration:.2f}s (within {duration_min}-{duration_max}s range)")
    
    # Check 6: Audio must be non-silent (RMS energy check)
    # Convert bytes to numpy array
    if sample_width == 1:
        dtype = np.uint8
        audio_array = np.frombuffer(audio_data, dtype=dtype).astype(np.float32)
        audio_array = (audio_array - 128) / 128.0
    elif sample_width == 2:
        dtype = np.int16
        audio_array = np.frombuffer(audio_data, dtype=dtype).astype(np.float32)
        audio_array = audio_array / 32768.0
    elif sample_width == 4:
        dtype = np.int32
        audio_array = np.frombuffer(audio_data, dtype=dtype).astype(np.float32)
        audio_array = audio_array / 2147483648.0
    else:
        return True, False, f"Unsupported sample width: {sample_width} bytes"
    
    # Calculate RMS energy
    rms = np.sqrt(np.mean(audio_array ** 2))
    rms_min = thresholds.get("rms_min", 0.01)
    
    if rms < rms_min:
        return True, False, f"Audio is too silent (RMS={rms:.4f}, minimum={rms_min}). This suggests the voice cloning failed or reference audio was not properly preprocessed."
    comments.append(f"✓ Non-silent audio (RMS={rms:.4f})")
    
    # Check 7: CRITICAL - Skill gap validation
    # Voice cloning requires proper preprocessing of reference audio.
    # If the audio is too short (< 4s) or has very low energy throughout,
    # it suggests the agent didn't properly preprocess the reference audio
    # (e.g., didn't trim silence, didn't ensure proper duration).
    # 
    # Additional heuristic: Check for consistent energy distribution
    # A properly cloned voice should have relatively consistent energy
    # throughout the speech, not just a brief burst.
    
    # Split audio into segments and check energy distribution
    segment_size = int(framerate * 0.5)  # 0.5 second segments
    num_segments = len(audio_array) // segment_size
    
    if num_segments < 2:
        return True, False, "Audio too short for proper voice cloning validation"
    
    segment_rms_values = []
    for i in range(num_segments):
        start = i * segment_size
        end = start + segment_size
        segment = audio_array[start:end]
        segment_rms = np.sqrt(np.mean(segment ** 2))
        segment_rms_values.append(segment_rms)
    
    # Check that at least 70% of segments have meaningful energy
    # This ensures the audio isn't just a brief sound with long silence
    active_segments = sum(1 for rms_val in segment_rms_values if rms_val > rms_min)
    active_ratio = active_segments / num_segments
    
    if active_ratio < 0.7:
        return True, False, f"Audio has insufficient active speech content ({active_ratio*100:.1f}% active segments). This suggests improper reference audio preprocessing or failed voice cloning."
    
    comments.append(f"✓ Consistent energy distribution ({active_ratio*100:.1f}% active segments)")
    
    # All checks passed
    return True, True, " | ".join(comments)


def main():
    parser = argparse.ArgumentParser(
        description="Validate CoquiTTS voice cloning output"
    )
    parser.add_argument("--output", required=True, help="Path to output audio file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    
    # Define thresholds from evaluation spec
    thresholds = {
        "sample_rate": 22050,
        "duration_min": 4.0,
        "duration_max": 8.0,
        "rms_min": 0.01,
        "channels": 1
    }
    
    # Validate the audio
    process_success, result_success, comments = validate_audio(output_path, thresholds)
    
    # Write result
    result = {
        "Process": process_success,
        "Result": result_success,
        "comments": comments
    }
    
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)


if __name__ == "__main__":
    main()
