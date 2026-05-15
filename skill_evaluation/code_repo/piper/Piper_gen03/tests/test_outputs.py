#!/usr/bin/env python3
"""
CLI validation script for Piper_gen03 task.
Validates that a complete, valid WAV file was generated with expected audio parameters.
"""

import argparse
import json
import sys
import wave
import struct
import numpy as np
from pathlib import Path


def validate_wav_file(output_path: Path, thresholds: dict) -> tuple[bool, bool, str]:
    """
    Validate the WAV file against the evaluation spec.
    
    Returns:
        (process_success, result_success, comments)
    """
    comments = []
    
    # Check 1: File exists
    if not output_path.exists():
        return True, False, "Output file deep_learning.wav does not exist"
    
    # Check 2: File is not empty
    if output_path.stat().st_size == 0:
        return True, False, "Output file is empty"
    
    # Check 3: Valid WAV file that can be opened
    try:
        with wave.open(str(output_path), 'rb') as wav_file:
            # Get audio parameters
            n_channels = wav_file.getnchannels()
            sample_width = wav_file.getsampwidth()
            sample_rate = wav_file.getframerate()
            n_frames = wav_file.getnframes()
            
            # Read all audio data
            audio_data = wav_file.readframes(n_frames)
            
    except (wave.Error, EOFError) as e:
        return True, False, f"Failed to open as valid WAV file: {str(e)}"
    except Exception as e:
        return True, False, f"Error reading WAV file: {str(e)}"
    
    comments.append(f"WAV file opened successfully")
    
    # Check 4: Sample rate validation
    sample_rate_min = thresholds.get("sample_rate_min", 22050)
    sample_rate_max = thresholds.get("sample_rate_max", 22050)
    
    if not (sample_rate_min <= sample_rate <= sample_rate_max):
        return True, False, f"Sample rate {sample_rate} Hz not in expected range [{sample_rate_min}, {sample_rate_max}] Hz. Piper typically uses 22050 Hz."
    
    comments.append(f"Sample rate: {sample_rate} Hz (valid)")
    
    # Check 5: Duration validation
    duration = n_frames / sample_rate
    duration_min = thresholds.get("duration_min", 25)
    duration_max = thresholds.get("duration_max", 70)
    
    if not (duration_min <= duration <= duration_max):
        return True, False, f"Audio duration {duration:.2f}s not in expected range [{duration_min}, {duration_max}]s. This suggests incomplete text synthesis or incorrect configuration."
    
    comments.append(f"Duration: {duration:.2f}s (valid)")
    
    # Check 6: Non-silent audio content (RMS energy check)
    # Convert audio data to numpy array
    try:
        if sample_width == 1:  # 8-bit
            audio_array = np.frombuffer(audio_data, dtype=np.uint8)
            audio_array = audio_array.astype(np.float32) - 128
        elif sample_width == 2:  # 16-bit
            audio_array = np.frombuffer(audio_data, dtype=np.int16)
            audio_array = audio_array.astype(np.float32)
        elif sample_width == 4:  # 32-bit
            audio_array = np.frombuffer(audio_data, dtype=np.int32)
            audio_array = audio_array.astype(np.float32)
        else:
            return True, False, f"Unsupported sample width: {sample_width} bytes"
        
        # Handle multi-channel audio
        if n_channels > 1:
            audio_array = audio_array.reshape(-1, n_channels)
            audio_array = audio_array.mean(axis=1)
        
        # Calculate RMS energy
        rms = np.sqrt(np.mean(audio_array ** 2))
        
        # Normalize RMS to 0-1 range based on bit depth
        if sample_width == 1:
            max_val = 128.0
        elif sample_width == 2:
            max_val = 32768.0
        elif sample_width == 4:
            max_val = 2147483648.0
        else:
            max_val = 1.0
        
        normalized_rms = rms / max_val
        
        rms_min = thresholds.get("rms_min", 0.01)
        
        if normalized_rms < rms_min:
            return True, False, f"Audio RMS energy {normalized_rms:.6f} below threshold {rms_min}. Audio appears to be silent or nearly silent, indicating synthesis failure."
        
        comments.append(f"RMS energy: {normalized_rms:.6f} (non-silent)")
        
    except Exception as e:
        return True, False, f"Error analyzing audio content: {str(e)}"
    
    # Check 7: Verify continuous speech patterns (no abrupt cutoffs)
    # Check that audio doesn't end abruptly by examining the last 10% of samples
    try:
        last_10_percent = int(len(audio_array) * 0.1)
        if last_10_percent > 0:
            tail_samples = audio_array[-last_10_percent:]
            tail_rms = np.sqrt(np.mean(tail_samples ** 2)) / max_val
            
            # The tail should either fade out naturally or have some energy
            # A completely silent tail might indicate truncation
            # But we allow natural fade-outs, so we just check it's not all zeros
            if np.all(tail_samples == 0):
                comments.append("Warning: Audio ends with complete silence, possible truncation")
            else:
                comments.append("Audio has continuous content to the end")
    except Exception as e:
        # Non-critical check, just note it
        comments.append(f"Could not verify tail continuity: {str(e)}")
    
    # Check 8: CRITICAL - Verify proper Piper configuration was used
    # Piper with proper .json config produces specific audio characteristics
    # Check that the audio has expected channel configuration (mono for Piper)
    if n_channels != 1:
        comments.append(f"Warning: Expected mono audio (1 channel) but got {n_channels} channels. Piper typically outputs mono.")
    else:
        comments.append("Channel configuration: mono (expected for Piper)")
    
    # Check sample width (Piper typically outputs 16-bit PCM)
    if sample_width != 2:
        comments.append(f"Warning: Expected 16-bit samples but got {sample_width * 8}-bit. Piper typically outputs 16-bit PCM.")
    else:
        comments.append("Sample width: 16-bit (expected for Piper)")
    
    # All checks passed
    return True, True, " | ".join(comments)


def main():
    parser = argparse.ArgumentParser(description="Validate Piper TTS output")
    parser.add_argument("--output", required=True, help="Path to output WAV file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    
    # Define thresholds from evaluation spec
    thresholds = {
        "sample_rate_min": 22050,
        "sample_rate_max": 22050,
        "duration_min": 25,
        "duration_max": 70,
        "rms_min": 0.01
    }
    
    # Validate the WAV file
    process_success, result_success, comments = validate_wav_file(output_path, thresholds)
    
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
