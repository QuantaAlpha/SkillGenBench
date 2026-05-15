#!/usr/bin/env python3
"""
CLI validation script for F5TTS_gen02 task.
Validates synthesized speech output with proper text normalization.
"""

import argparse
import json
import sys
import wave
import numpy as np
from pathlib import Path


def validate_audio(output_path, thresholds):
    """
    Validate audio file meets all requirements.
    
    Returns:
        tuple: (process_success, result_success, comments)
    """
    comments = []
    
    # Check 1: File exists
    if not output_path.exists():
        return True, False, "Output file does not exist"
    
    # Check 2: Valid WAV file (audio_open metric)
    try:
        with wave.open(str(output_path), 'rb') as wav_file:
            sample_rate = wav_file.getframerate()
            n_channels = wav_file.getnchannels()
            n_frames = wav_file.getnframes()
            sample_width = wav_file.getsampwidth()
            
            # Read audio data
            audio_data = wav_file.readframes(n_frames)
            
    except Exception as e:
        return True, False, f"Failed to open or read WAV file: {str(e)}"
    
    comments.append(f"Valid WAV file: {n_channels} channel(s), {sample_width} bytes per sample")
    
    # Check 3: Sample rate validation (sample_rate metric)
    expected_sample_rate = thresholds.get("sample_rate", 24000)
    if sample_rate != expected_sample_rate:
        return True, False, f"Sample rate is {sample_rate} Hz, expected {expected_sample_rate} Hz"
    
    comments.append(f"Sample rate: {sample_rate} Hz (correct)")
    
    # Check 4: Duration validation (duration_range metric)
    duration = n_frames / sample_rate
    min_duration = thresholds.get("min_duration", 30)
    max_duration = thresholds.get("max_duration", 90)
    
    if duration < min_duration:
        return True, False, f"Duration {duration:.2f}s is below minimum {min_duration}s"
    
    if duration > max_duration:
        return True, False, f"Duration {duration:.2f}s exceeds maximum {max_duration}s"
    
    comments.append(f"Duration: {duration:.2f}s (within {min_duration}-{max_duration}s range)")
    
    # Check 5: Non-silent audio with speech energy (loudness_range metric)
    # Convert audio bytes to numpy array
    if sample_width == 1:
        dtype = np.uint8
    elif sample_width == 2:
        dtype = np.int16
    elif sample_width == 4:
        dtype = np.int32
    else:
        return True, False, f"Unsupported sample width: {sample_width}"
    
    audio_array = np.frombuffer(audio_data, dtype=dtype)
    
    # Handle multi-channel audio
    if n_channels > 1:
        audio_array = audio_array.reshape(-1, n_channels)
        # Use first channel for analysis
        audio_array = audio_array[:, 0]
    
    # Check if audio is completely silent
    if np.all(audio_array == 0):
        return True, False, "Audio is completely silent"
    
    # Calculate RMS in dB
    # Normalize to [-1, 1] range
    if dtype == np.uint8:
        audio_normalized = (audio_array.astype(np.float32) - 128) / 128.0
    else:
        max_val = np.iinfo(dtype).max
        audio_normalized = audio_array.astype(np.float32) / max_val
    
    rms = np.sqrt(np.mean(audio_normalized ** 2))
    
    if rms == 0:
        return True, False, "Audio has zero RMS energy"
    
    rms_db = 20 * np.log10(rms)
    
    min_rms_db = thresholds.get("min_rms_db", -60)
    max_rms_db = thresholds.get("max_rms_db", -10)
    
    if rms_db < min_rms_db:
        return True, False, f"Audio RMS {rms_db:.2f} dB is too quiet (below {min_rms_db} dB)"
    
    if rms_db > max_rms_db:
        comments.append(f"Warning: Audio RMS {rms_db:.2f} dB is very loud (above {max_rms_db} dB)")
    else:
        comments.append(f"Audio RMS: {rms_db:.2f} dB (non-silent)")
    
    # Check 6: CRITICAL - Skill gap validation
    # Verify that audio has proper speech characteristics indicating successful normalization
    # If text normalization failed, the audio would either:
    # 1. Be very short (synthesis failure/truncation)
    # 2. Have unnatural patterns (digit-by-digit pronunciation)
    # 3. Have irregular energy distribution
    
    # Check for speech-like energy distribution across the audio
    # Divide audio into segments and check for variation
    segment_size = sample_rate  # 1-second segments
    n_segments = len(audio_normalized) // segment_size
    
    if n_segments < 10:
        return True, False, f"Audio too short for proper speech analysis ({n_segments} segments)"
    
    segment_rms = []
    for i in range(min(n_segments, 30)):  # Check up to 30 segments
        start = i * segment_size
        end = start + segment_size
        segment = audio_normalized[start:end]
        seg_rms = np.sqrt(np.mean(segment ** 2))
        if seg_rms > 0:
            segment_rms.append(20 * np.log10(seg_rms))
    
    if len(segment_rms) < 10:
        return True, False, "Insufficient non-silent segments for speech validation"
    
    # Check for variation in energy (speech has natural variation)
    rms_std = np.std(segment_rms)
    if rms_std < 2.0:
        return True, False, f"Audio lacks natural speech variation (std={rms_std:.2f} dB), may indicate synthesis failure or improper text normalization"
    
    comments.append(f"Speech energy variation: {rms_std:.2f} dB (indicates natural prosody)")
    
    # Check for consistent non-silent regions (proper synthesis should have continuous speech)
    silent_threshold_db = -50
    silent_segments = sum(1 for rms in segment_rms if rms < silent_threshold_db)
    silent_ratio = silent_segments / len(segment_rms)
    
    if silent_ratio > 0.3:
        return True, False, f"Too many silent segments ({silent_ratio:.1%}), may indicate synthesis failure"
    
    comments.append(f"Non-silent segments: {(1-silent_ratio)*100:.1f}% (good coverage)")
    
    # All checks passed
    return True, True, "; ".join(comments)


def main():
    parser = argparse.ArgumentParser(description="Validate F5TTS synthesis output")
    parser.add_argument("--output", required=True, help="Path to output WAV file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to groundtruth file (not used)")
    parser.add_argument("--groundtruth-dir", help="Path to groundtruth directory (not used)")
    parser.add_argument("--input-dir", help="Path to input directory (not used)")
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    
    # Define thresholds from evaluation spec
    thresholds = {
        "sample_rate": 24000,
        "min_duration": 30,
        "max_duration": 90,
        "min_rms_db": -60,
        "max_rms_db": -10
    }
    
    # Validate audio
    process_success, result_success, comments = validate_audio(output_path, thresholds)
    
    # Write result
    result = {
        "Process": process_success,
        "Result": result_success,
        "comments": comments
    }
    
    with open(result_path, 'a') as f:
        f.write(json.dumps(result) + '\n')
    
    sys.exit(0)


if __name__ == "__main__":
    main()
