#!/usr/bin/env python3
"""
CLI validation script for CoquiTTS_gen02 task.
Validates synthesized speech audio file meets all specifications.
"""

import argparse
import json
import sys
import wave
import struct
import numpy as np
from pathlib import Path


def validate_audio(output_path, result_path):
    """
    Validate the synthesized audio file against task specifications.
    
    Returns:
        tuple: (process_success, result_success, comments)
    """
    comments = []
    
    # Check if output file exists
    if not Path(output_path).exists():
        return True, False, "Output file does not exist"
    
    # Try to open as WAV file
    try:
        with wave.open(output_path, 'rb') as wav_file:
            # Get audio properties
            n_channels = wav_file.getnchannels()
            sample_width = wav_file.getsampwidth()
            framerate = wav_file.getframerate()
            n_frames = wav_file.getnframes()
            
            # Read audio data
            audio_data = wav_file.readframes(n_frames)
            
    except Exception as e:
        return True, False, f"Failed to open or read WAV file: {str(e)}"
    
    # Validate sample rate (CRITICAL: must be exactly 22050 Hz)
    if framerate != 22050:
        comments.append(f"Sample rate is {framerate} Hz, expected exactly 22050 Hz (indicates incorrect model selection)")
        return True, False, "; ".join(comments)
    
    # Validate mono channel
    if n_channels != 1:
        comments.append(f"Audio has {n_channels} channels, expected mono (1 channel)")
        return True, False, "; ".join(comments)
    
    # Validate 16-bit PCM encoding
    if sample_width != 2:  # 2 bytes = 16 bits
        comments.append(f"Audio uses {sample_width * 8}-bit encoding, expected 16-bit PCM")
        return True, False, "; ".join(comments)
    
    # Calculate duration
    duration = n_frames / framerate
    
    # Validate duration range (8-25 seconds)
    if duration < 8:
        comments.append(f"Audio duration {duration:.2f}s is too short (minimum 8s)")
        return True, False, "; ".join(comments)
    
    if duration > 25:
        comments.append(f"Audio duration {duration:.2f}s is too long (maximum 25s)")
        return True, False, "; ".join(comments)
    
    # Convert audio data to numpy array for analysis
    try:
        # Unpack 16-bit PCM data
        audio_samples = np.array(struct.unpack(f'{n_frames}h', audio_data), dtype=np.float32)
        # Normalize to [-1, 1]
        audio_samples = audio_samples / 32768.0
    except Exception as e:
        return True, False, f"Failed to parse audio samples: {str(e)}"
    
    # Calculate RMS energy
    rms = np.sqrt(np.mean(audio_samples ** 2))
    
    # Validate non-silent audio (RMS > 0.01)
    if rms < 0.01:
        comments.append(f"Audio RMS energy {rms:.4f} is too low (minimum 0.01), indicates silent or failed synthesis")
        return True, False, "; ".join(comments)
    
    # Check for continuous speech energy patterns (no long silent gaps)
    # This validates proper text normalization without synthesis artifacts
    # Split audio into 0.5-second windows and check for silent gaps
    window_size = int(0.5 * framerate)  # 0.5 second windows
    num_windows = len(audio_samples) // window_size
    
    if num_windows > 0:
        silent_windows = 0
        for i in range(num_windows):
            window = audio_samples[i * window_size:(i + 1) * window_size]
            window_rms = np.sqrt(np.mean(window ** 2))
            if window_rms < 0.005:  # Very low energy threshold for silence detection
                silent_windows += 1
        
        # Check if more than 30% of windows are silent (indicates synthesis failure)
        silent_ratio = silent_windows / num_windows
        if silent_ratio > 0.3:
            comments.append(f"Audio has {silent_ratio:.1%} silent windows, indicates synthesis artifacts from unnormalized punctuation")
            return True, False, "; ".join(comments)
    
    # Check for continuous energy distribution (no abnormal gaps)
    # Calculate energy in first half vs second half
    mid_point = len(audio_samples) // 2
    first_half_rms = np.sqrt(np.mean(audio_samples[:mid_point] ** 2))
    second_half_rms = np.sqrt(np.mean(audio_samples[mid_point:] ** 2))
    
    # Both halves should have reasonable energy (not one silent half)
    if first_half_rms < 0.005 or second_half_rms < 0.005:
        comments.append("Audio has uneven energy distribution, indicates incomplete synthesis")
        return True, False, "; ".join(comments)
    
    # All validations passed
    comments.append(f"Valid WAV file: 22050 Hz, mono, 16-bit PCM, {duration:.2f}s duration, RMS={rms:.4f}")
    return True, True, "; ".join(comments)


def main():
    parser = argparse.ArgumentParser(description="Validate CoquiTTS audio synthesis output")
    parser.add_argument("--output", required=True, help="Path to output audio file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to ground truth file (not used)")
    parser.add_argument("--groundtruth-dir", help="Path to ground truth directory (not used)")
    parser.add_argument("--input-dir", help="Path to input directory (not used)")
    
    args = parser.parse_args()
    
    # Perform validation
    process_success, result_success, comments = validate_audio(args.output, args.result)
    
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
