#!/usr/bin/env python3
"""
CLI validation script for F5TTS_gen05 task.
Validates synthesized speech audio with proper text normalization.
"""

import argparse
import json
import sys
import wave
import numpy as np
from pathlib import Path


def validate_audio(output_path: Path, thresholds: dict) -> tuple[bool, bool, str]:
    """
    Validate the synthesized audio file.
    
    Returns:
        (process_success, result_success, comments)
    """
    comments = []
    
    # Check file exists
    if not output_path.exists():
        return True, False, "Output file does not exist"
    
    # Check it's a WAV file and can be opened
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
    
    comments.append(f"Audio opened successfully: {n_channels} channel(s), {sample_width} bytes/sample")
    
    # Validate sample rate (24kHz required)
    expected_sample_rate = thresholds.get("sample_rate", 24000)
    if framerate != expected_sample_rate:
        return True, False, f"Sample rate is {framerate} Hz, expected {expected_sample_rate} Hz"
    comments.append(f"Sample rate correct: {framerate} Hz")
    
    # Calculate duration
    duration = n_frames / framerate
    min_duration = thresholds.get("min_duration", 10.0)
    max_duration = thresholds.get("max_duration", 300.0)
    
    if duration < min_duration:
        return True, False, f"Duration {duration:.2f}s is below minimum {min_duration}s"
    if duration > max_duration:
        return True, False, f"Duration {duration:.2f}s exceeds maximum {max_duration}s"
    comments.append(f"Duration valid: {duration:.2f}s (range: {min_duration}-{max_duration}s)")
    
    # Convert audio data to numpy array for analysis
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
    
    # Handle multi-channel audio
    if n_channels > 1:
        audio_array = audio_array.reshape(-1, n_channels)
        audio_array = np.mean(audio_array, axis=1)
    
    # Calculate RMS (loudness check)
    rms = np.sqrt(np.mean(audio_array ** 2))
    min_rms = thresholds.get("min_rms", 0.01)
    max_rms = thresholds.get("max_rms", 1.0)
    
    if rms < min_rms:
        return True, False, f"Audio RMS {rms:.4f} is below minimum {min_rms} (likely silent or too quiet)"
    if rms > max_rms:
        return True, False, f"Audio RMS {rms:.4f} exceeds maximum {max_rms} (likely clipping or invalid)"
    comments.append(f"Audio loudness valid: RMS={rms:.4f} (range: {min_rms}-{max_rms})")
    
    # CRITICAL: Skill gap validation - check for continuous speech patterns
    # Text normalization is essential for F5TTS. Without it, the model fails or produces
    # malformed audio with gaps, artifacts, or very uneven amplitude distribution.
    # We check for speech continuity by analyzing the audio in segments.
    
    # Split audio into 100ms segments and check for consistent energy
    segment_duration = 0.1  # 100ms
    segment_samples = int(segment_duration * framerate)
    n_segments = len(audio_array) // segment_samples
    
    if n_segments < 10:
        comments.append("Warning: Audio too short for detailed continuity analysis")
    else:
        segment_rms_values = []
        for i in range(n_segments):
            start = i * segment_samples
            end = start + segment_samples
            segment = audio_array[start:end]
            segment_rms = np.sqrt(np.mean(segment ** 2))
            segment_rms_values.append(segment_rms)
        
        segment_rms_array = np.array(segment_rms_values)
        
        # Check for too many silent segments (indicates preprocessing failure)
        silent_threshold = min_rms * 0.5
        silent_segments = np.sum(segment_rms_array < silent_threshold)
        silent_ratio = silent_segments / n_segments
        
        if silent_ratio > 0.3:
            return True, False, (
                f"Audio contains {silent_ratio*100:.1f}% silent segments, "
                "indicating likely text normalization failure. "
                "Unnormalized numbers/symbols typically cause synthesis errors."
            )
        
        # Check for reasonable energy distribution (not too spiky)
        # Proper text normalization leads to smooth, continuous speech
        rms_std = np.std(segment_rms_array)
        rms_mean = np.mean(segment_rms_array)
        coefficient_of_variation = rms_std / rms_mean if rms_mean > 0 else float('inf')
        
        if coefficient_of_variation > 2.0:
            return True, False, (
                f"Audio shows highly irregular energy distribution (CV={coefficient_of_variation:.2f}), "
                "suggesting synthesis artifacts from improper text preprocessing. "
                "Text normalization is required for numbers, abbreviations, and special characters."
            )
        
        comments.append(
            f"Speech continuity validated: {silent_ratio*100:.1f}% silent segments, "
            f"energy CV={coefficient_of_variation:.2f}"
        )
    
    # Additional check: verify audio has reasonable dynamic range
    audio_max = np.max(np.abs(audio_array))
    if audio_max < 0.05:
        return True, False, (
            f"Audio peak amplitude {audio_max:.4f} is too low, "
            "suggesting synthesis failure or improper text normalization"
        )
    comments.append(f"Peak amplitude: {audio_max:.4f}")
    
    return True, True, " | ".join(comments)


def main():
    parser = argparse.ArgumentParser(description="Validate F5TTS synthesized audio")
    parser.add_argument("--output", required=True, help="Path to output audio file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    
    # Thresholds from evaluation spec
    thresholds = {
        "sample_rate": 24000,
        "min_duration": 10.0,
        "max_duration": 300.0,
        "min_rms": 0.01,
        "max_rms": 1.0
    }
    
    # Validate the audio
    process_success, result_success, comments = validate_audio(output_path, thresholds)
    
    # Write result
    result_data = {
        "Process": process_success,
        "Result": result_success,
        "comments": comments
    }
    
    with open(result_path, 'a') as f:
        f.write(json.dumps(result_data) + '\n')
    
    sys.exit(0)


if __name__ == "__main__":
    main()
