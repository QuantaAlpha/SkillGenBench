#!/usr/bin/env python3
"""
CLI validation script for Piper_gen02 task.
Validates that quantum_speech.wav is a valid WAV file with correct properties
and contains continuous audible speech without silence or corruption.
"""

import argparse
import json
import sys
import wave
import numpy as np
from pathlib import Path


def validate_audio(output_path: Path, result_path: Path):
    """
    Validate the generated audio file according to the evaluation spec.
    
    Checks:
    1. File exists and is a valid WAV file
    2. Sample rate is 22050 Hz
    3. Duration is between 10-60 seconds
    4. Audio contains continuous non-silent content (RMS energy above threshold)
    5. No corrupted segments (extreme spikes or dropouts)
    """
    comments = []
    process_ok = True
    result_ok = True
    
    # Check 1: File exists
    if not output_path.exists():
        comments.append(f"Output file {output_path} does not exist")
        result = {
            "Process": False,
            "Result": False,
            "comments": "; ".join(comments)
        }
        with open(result_path, 'a') as f:
            f.write(json.dumps(result) + '\n')
        return
    
    # Check 2: Valid WAV file (audio_open metric)
    try:
        with wave.open(str(output_path), 'rb') as wav_file:
            sample_rate = wav_file.getframerate()
            n_channels = wav_file.getnchannels()
            n_frames = wav_file.getnframes()
            sample_width = wav_file.getsampwidth()
            
            # Read audio data
            audio_data = wav_file.readframes(n_frames)
            
        comments.append("WAV file is valid and readable")
    except Exception as e:
        comments.append(f"Failed to open WAV file: {str(e)}")
        result = {
            "Process": False,
            "Result": False,
            "comments": "; ".join(comments)
        }
        with open(result_path, 'a') as f:
            f.write(json.dumps(result) + '\n')
        return
    
    # Check 3: Sample rate must be 22050 Hz (sample_rate metric)
    if sample_rate != 22050:
        comments.append(f"Sample rate is {sample_rate} Hz, expected 22050 Hz")
        result_ok = False
    else:
        comments.append(f"Sample rate is correct: {sample_rate} Hz")
    
    # Check 4: Duration range (duration_range metric)
    duration = n_frames / sample_rate
    if duration < 10:
        comments.append(f"Duration {duration:.2f}s is too short (minimum 10s)")
        result_ok = False
    elif duration > 60:
        comments.append(f"Duration {duration:.2f}s is too long (maximum 60s)")
        result_ok = False
    else:
        comments.append(f"Duration {duration:.2f}s is within valid range [10, 60]s")
    
    # Check 5: Audio content analysis (loudness_range metric)
    # Convert audio data to numpy array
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
        comments.append(f"Unsupported sample width: {sample_width}")
        result_ok = False
        result = {
            "Process": process_ok,
            "Result": result_ok,
            "comments": "; ".join(comments)
        }
        with open(result_path, 'a') as f:
            f.write(json.dumps(result) + '\n')
        return
    
    # Handle multi-channel audio by averaging channels
    if n_channels > 1:
        audio_array = audio_array.reshape(-1, n_channels)
        audio_array = np.mean(audio_array, axis=1)
    
    # Check for continuous non-silent content using 1-second windows
    window_size = sample_rate  # 1 second
    silence_threshold_db = -50  # From thresholds
    min_rms_db = -60  # From thresholds
    
    num_windows = int(np.floor(len(audio_array) / window_size))
    silent_windows = 0
    low_energy_windows = 0
    
    for i in range(num_windows):
        start = i * window_size
        end = start + window_size
        window = audio_array[start:end]
        
        # Calculate RMS energy
        rms = np.sqrt(np.mean(window ** 2))
        
        # Convert to dB (avoid log(0))
        if rms > 0:
            rms_db = 20 * np.log10(rms)
        else:
            rms_db = -100  # Very low value for silence
        
        if rms_db < silence_threshold_db:
            silent_windows += 1
        if rms_db < min_rms_db:
            low_energy_windows += 1
    
    # Check for extended silence (indicates improper synthesis)
    if num_windows > 0:
        silent_ratio = silent_windows / num_windows
        if silent_ratio > 0.3:  # More than 30% silent windows
            comments.append(f"Audio contains too much silence: {silent_ratio*100:.1f}% of windows below {silence_threshold_db} dB")
            result_ok = False
        else:
            comments.append(f"Audio has acceptable silence ratio: {silent_ratio*100:.1f}%")
        
        low_energy_ratio = low_energy_windows / num_windows
        if low_energy_ratio > 0.5:  # More than 50% very low energy
            comments.append(f"Audio has too many low-energy segments: {low_energy_ratio*100:.1f}% below {min_rms_db} dB")
            result_ok = False
    
    # Check 6: Detect corruption (extreme amplitude spikes or dropouts)
    max_amplitude = np.max(np.abs(audio_array))
    if max_amplitude > 0.99:
        comments.append(f"Audio may contain clipping (max amplitude: {max_amplitude:.3f})")
        # This is a warning but not necessarily a failure
    
    # Check for dropout patterns (consecutive zeros)
    zero_threshold = 0.001
    is_zero = np.abs(audio_array) < zero_threshold
    max_consecutive_zeros = 0
    current_zeros = 0
    
    for val in is_zero:
        if val:
            current_zeros += 1
            max_consecutive_zeros = max(max_consecutive_zeros, current_zeros)
        else:
            current_zeros = 0
    
    # If more than 0.5 seconds of consecutive zeros, likely corrupted
    if max_consecutive_zeros > sample_rate * 0.5:
        comments.append(f"Audio contains dropout pattern: {max_consecutive_zeros/sample_rate:.2f}s of consecutive silence")
        result_ok = False
    
    # CRITICAL: Skill gap validation
    # Check if audio is garbled or has improper phonemization
    # This happens when language_code doesn't match input text language
    # Garbled audio typically has:
    # - Very low overall RMS energy (mostly silence)
    # - Or very erratic energy patterns
    
    overall_rms = np.sqrt(np.mean(audio_array ** 2))
    if overall_rms > 0:
        overall_rms_db = 20 * np.log10(overall_rms)
    else:
        overall_rms_db = -100
    
    if overall_rms_db < -40:
        comments.append(f"Overall audio energy is very low ({overall_rms_db:.1f} dB), suggesting garbled or silent output from language mismatch")
        result_ok = False
    else:
        comments.append(f"Overall audio energy is acceptable: {overall_rms_db:.1f} dB")
    
    # Check for proper speech-like characteristics
    # Real speech has energy variation but not extreme
    if num_windows > 1:
        window_rms_values = []
        for i in range(num_windows):
            start = i * window_size
            end = start + window_size
            window = audio_array[start:end]
            rms = np.sqrt(np.mean(window ** 2))
            if rms > 0:
                window_rms_values.append(20 * np.log10(rms))
        
        if len(window_rms_values) > 0:
            rms_std = np.std(window_rms_values)
            # Garbled audio often has very high variance or very low variance
            if rms_std < 2:
                comments.append(f"Audio has suspiciously uniform energy (std: {rms_std:.2f} dB), may indicate improper synthesis")
                result_ok = False
            elif rms_std > 30:
                comments.append(f"Audio has erratic energy patterns (std: {rms_std:.2f} dB), may indicate corruption")
                result_ok = False
    
    # Write result
    result = {
        "Process": process_ok,
        "Result": result_ok,
        "comments": "; ".join(comments)
    }
    
    with open(result_path, 'a') as f:
        f.write(json.dumps(result) + '\n')


def main():
    parser = argparse.ArgumentParser(description='Validate Piper audio generation output')
    parser.add_argument('--output', required=True, help='Path to output audio file')
    parser.add_argument('--result', required=True, help='Path to result JSON file')
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    
    validate_audio(output_path, result_path)
    
    sys.exit(0)


if __name__ == '__main__':
    main()
