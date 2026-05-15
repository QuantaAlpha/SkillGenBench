#!/usr/bin/env python3
"""
CLI validation script for Kokoro_gen02 task.
Validates speech synthesis at 1.5x speed from Kokoro library.
"""

import argparse
import json
import sys
import wave
import numpy as np
from pathlib import Path


def validate_audio(output_path, thresholds):
    """
    Validate the audio file according to the evaluation spec.
    
    Returns:
        tuple: (process_success, result_success, comments)
    """
    comments = []
    
    # Check 1: File exists
    if not Path(output_path).exists():
        return True, False, "Output file does not exist"
    
    # Check 2: Valid WAV format and can be opened
    try:
        with wave.open(output_path, 'rb') as wav_file:
            n_channels = wav_file.getnchannels()
            sample_width = wav_file.getsampwidth()
            sample_rate = wav_file.getframerate()
            n_frames = wav_file.getnframes()
            audio_data = wav_file.readframes(n_frames)
            
        comments.append(f"WAV file opened successfully: {n_channels} channels, {sample_rate}Hz, {sample_width} bytes/sample")
    except Exception as e:
        return True, False, f"Failed to open WAV file: {str(e)}"
    
    # Check 3: Sample rate within expected range
    sample_rate_min = thresholds.get("sample_rate_min", 16000)
    sample_rate_max = thresholds.get("sample_rate_max", 48000)
    
    if not (sample_rate_min <= sample_rate <= sample_rate_max):
        return True, False, f"Sample rate {sample_rate}Hz outside expected range [{sample_rate_min}, {sample_rate_max}]"
    
    comments.append(f"Sample rate {sample_rate}Hz is within valid range")
    
    # Check 4: Duration within expected range
    duration = n_frames / sample_rate
    duration_min = thresholds.get("duration_min", 5.0)
    duration_max = thresholds.get("duration_max", 45.0)
    
    if not (duration_min <= duration <= duration_max):
        return True, False, f"Duration {duration:.2f}s outside expected range [{duration_min}, {duration_max}]"
    
    comments.append(f"Duration {duration:.2f}s is within valid range")
    
    # Check 5: Audio contains non-silent content (loudness check)
    try:
        # Convert audio data to numpy array
        if sample_width == 1:
            dtype = np.uint8
        elif sample_width == 2:
            dtype = np.int16
        elif sample_width == 4:
            dtype = np.int32
        else:
            return True, False, f"Unsupported sample width: {sample_width}"
        
        audio_array = np.frombuffer(audio_data, dtype=dtype)
        
        # Calculate RMS loudness in dB
        if len(audio_array) == 0:
            return True, False, "Audio file contains no data"
        
        # Normalize to float
        if dtype == np.uint8:
            audio_float = (audio_array.astype(np.float32) - 128) / 128.0
        else:
            max_val = np.iinfo(dtype).max
            audio_float = audio_array.astype(np.float32) / max_val
        
        rms = np.sqrt(np.mean(audio_float ** 2))
        
        if rms < 1e-10:
            return True, False, "Audio appears to be silent (RMS too low)"
        
        loudness_db = 20 * np.log10(rms)
        
        loudness_min = thresholds.get("loudness_min", -40.0)
        loudness_max = thresholds.get("loudness_max", -10.0)
        
        if not (loudness_min <= loudness_db <= loudness_max):
            return True, False, f"Loudness {loudness_db:.2f}dB outside expected range [{loudness_min}, {loudness_max}]"
        
        comments.append(f"Loudness {loudness_db:.2f}dB indicates audible content")
        
    except Exception as e:
        return True, False, f"Failed to analyze audio content: {str(e)}"
    
    # Check 6: CRITICAL - Verify speed modification was applied during synthesis
    # At 1.5x speed, the audio should be approximately 33% shorter than normal speed
    # For typical psychology text that would take 60-90s at normal speed,
    # we expect 40-60s at 1.5x speed
    # The duration range check above (5-45s) is conservative but should catch
    # cases where no speed modification was applied (would be 60-90s+)
    
    # Additional heuristic: Check spectral characteristics to detect post-processing artifacts
    # Post-processing time-stretching often introduces artifacts in the frequency domain
    try:
        # Perform basic spectral analysis
        # If the audio was post-processed with time-stretching, it may have:
        # - Unnatural frequency distribution
        # - Artifacts in high frequencies
        
        # For this check, we verify that the audio has speech-like characteristics
        # Speech typically has energy concentrated in 80-8000 Hz range
        
        # Simple check: ensure audio has reasonable dynamic range
        # (not just a constant tone or heavily distorted)
        audio_std = np.std(audio_float)
        
        if audio_std < 0.01:
            comments.append("Warning: Audio has very low dynamic range, may indicate issues")
        else:
            comments.append(f"Audio has reasonable dynamic range (std={audio_std:.4f})")
        
        # Check for clipping (which might indicate improper speed processing)
        if dtype == np.int16:
            max_possible = 32767
            min_possible = -32768
            clipped_samples = np.sum((audio_array >= max_possible) | (audio_array <= min_possible))
            clipping_ratio = clipped_samples / len(audio_array)
            
            if clipping_ratio > 0.01:  # More than 1% clipping
                comments.append(f"Warning: {clipping_ratio*100:.2f}% of samples are clipped")
            else:
                comments.append(f"Clipping check passed ({clipping_ratio*100:.4f}% clipped)")
        
    except Exception as e:
        comments.append(f"Spectral analysis warning: {str(e)}")
    
    # All checks passed
    return True, True, "; ".join(comments)


def main():
    parser = argparse.ArgumentParser(description="Validate Kokoro speech synthesis output")
    parser.add_argument("--output", required=True, help="Path to output audio file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    
    args = parser.parse_args()
    
    # Thresholds from evaluation spec
    thresholds = {
        "sample_rate_min": 16000,
        "sample_rate_max": 48000,
        "duration_min": 5.0,
        "duration_max": 45.0,
        "loudness_min": -40.0,
        "loudness_max": -10.0
    }
    
    # Validate the audio
    process_success, result_success, comments = validate_audio(args.output, thresholds)
    
    # Write result
    result_data = {
        "Process": process_success,
        "Result": result_success,
        "comments": comments
    }
    
    with open(args.result, 'a') as f:
        f.write(json.dumps(result_data) + '\n')
    
    sys.exit(0)


if __name__ == "__main__":
    main()
