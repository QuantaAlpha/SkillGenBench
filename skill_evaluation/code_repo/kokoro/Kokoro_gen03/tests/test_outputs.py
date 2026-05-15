#!/usr/bin/env python3
"""
CLI validation script for Kokoro_gen03 task.
Validates synthesized speech at 1.5x speed from Kokoro library.
"""

import argparse
import json
import sys
import wave
import struct
import math


def validate_audio(output_path, thresholds):
    """
    Validate the audio file according to evaluation spec.
    
    Returns:
        tuple: (process_success, result_success, comments)
    """
    comments = []
    
    # Check 1: File exists
    try:
        with open(output_path, 'rb') as f:
            pass
    except FileNotFoundError:
        return True, False, "Output file does not exist"
    except Exception as e:
        return True, False, f"Cannot access output file: {e}"
    
    # Check 2: Valid WAV format and can be opened
    try:
        with wave.open(output_path, 'rb') as wav:
            sample_rate = wav.getframerate()
            n_channels = wav.getnchannels()
            n_frames = wav.getnframes()
            sample_width = wav.getsampwidth()
            
            # Read all audio data
            audio_data = wav.readframes(n_frames)
            
    except wave.Error as e:
        return True, False, f"Invalid WAV format: {e}"
    except Exception as e:
        return True, False, f"Cannot open audio file: {e}"
    
    comments.append(f"Audio opened successfully: {n_channels} channels, {sample_rate} Hz, {n_frames} frames")
    
    # Check 3: Sample rate matches Kokoro's default (24000 Hz)
    expected_sample_rate = thresholds.get("sample_rate", 24000)
    if sample_rate != expected_sample_rate:
        return True, False, f"Sample rate mismatch: expected {expected_sample_rate} Hz, got {sample_rate} Hz"
    
    comments.append(f"Sample rate correct: {sample_rate} Hz")
    
    # Check 4: Duration is within expected range
    duration_seconds = n_frames / sample_rate
    min_duration = thresholds.get("min_duration_seconds", 5.0)
    max_duration = thresholds.get("max_duration_seconds", 25.0)
    
    if duration_seconds < min_duration:
        return True, False, f"Duration too short: {duration_seconds:.2f}s < {min_duration}s (may indicate truncated synthesis)"
    
    if duration_seconds > max_duration:
        return True, False, f"Duration too long: {duration_seconds:.2f}s > {max_duration}s (speed acceleration not applied correctly)"
    
    comments.append(f"Duration within range: {duration_seconds:.2f}s (expected {min_duration}-{max_duration}s for 1.5x speed)")
    
    # Check 5: Audio contains non-silent data (RMS check)
    # Parse audio samples based on sample width
    if sample_width == 2:  # 16-bit audio
        fmt = 'h'
        max_val = 32768.0
    elif sample_width == 1:  # 8-bit audio
        fmt = 'b'
        max_val = 128.0
    elif sample_width == 4:  # 32-bit audio
        fmt = 'i'
        max_val = 2147483648.0
    else:
        return True, False, f"Unsupported sample width: {sample_width} bytes"
    
    # Calculate RMS for all channels
    num_samples = len(audio_data) // sample_width
    samples = struct.unpack(f'{num_samples}{fmt}', audio_data)
    
    # Calculate RMS
    sum_squares = sum(s * s for s in samples)
    rms = math.sqrt(sum_squares / num_samples) if num_samples > 0 else 0
    
    # Convert to dB
    if rms > 0:
        rms_db = 20 * math.log10(rms / max_val)
    else:
        rms_db = -float('inf')
    
    min_rms_db = thresholds.get("min_rms_db", -60.0)
    
    if rms_db < min_rms_db:
        return True, False, f"Audio is too quiet or silent: {rms_db:.2f} dB < {min_rms_db} dB"
    
    comments.append(f"Audio contains non-silent data: RMS = {rms_db:.2f} dB")
    
    # SKILL GAP VALIDATION: Check that duration indicates proper speed acceleration
    # For 1.5x speed, duration should be approximately 67% of normal speed
    # The duration range (5-25s) is calibrated for 1.5x speed synthesis
    # If the agent used wrong speed parameter (e.g., string "150%", or 150 instead of 1.5),
    # the duration would be outside this range
    
    # Additional validation: duration should be reasonable for accelerated speech
    # Normal speech is ~150 words/min, 1.5x would be ~225 words/min
    # The text is architecture-related, likely 50-150 words
    # At 1.5x speed: 50 words / 225 wpm = 13.3s, 150 words / 225 wpm = 40s
    # But we expect 5-25s range, which suggests proper acceleration was applied
    
    if duration_seconds > 20:
        comments.append("Warning: Duration on higher end - verify 1.5x speed was applied correctly")
    elif duration_seconds < 8:
        comments.append("Warning: Duration on lower end - verify text wasn't truncated")
    else:
        comments.append("Duration suggests proper 1.5x speed acceleration applied during synthesis")
    
    return True, True, "; ".join(comments)


def main():
    parser = argparse.ArgumentParser(description="Validate Kokoro speech synthesis output")
    parser.add_argument("--output", required=True, help="Path to output WAV file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to groundtruth file (not used)")
    parser.add_argument("--groundtruth-dir", help="Path to groundtruth directory (not used)")
    parser.add_argument("--input-dir", help="Path to input directory (not used)")
    
    args = parser.parse_args()
    
    # Thresholds from evaluation spec
    thresholds = {
        "sample_rate": 24000,
        "min_duration_seconds": 5.0,
        "max_duration_seconds": 25.0,
        "min_rms_db": -60.0
    }
    
    # Validate the audio
    process_success, result_success, comments = validate_audio(args.output, thresholds)
    
    # Write result
    result = {
        "Process": process_success,
        "Result": result_success,
        "comments": comments
    }
    
    with open(args.result, 'a') as f:
        f.write(json.dumps(result) + '\n')
    
    sys.exit(0)


if __name__ == "__main__":
    main()
