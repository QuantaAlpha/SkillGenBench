#!/usr/bin/env python3
"""
CLI validation script for F5TTS_gen04 task.
Validates synthesized speech output against F5-TTS specific requirements.
"""

import argparse
import json
import sys
import wave
from pathlib import Path

import numpy as np


def validate_audio(output_path: Path, thresholds: dict) -> tuple[bool, bool, str]:
    """
    Validate the synthesized audio file against F5-TTS requirements.
    
    Returns:
        tuple: (process_success, result_success, comments)
    """
    comments = []
    
    # Check if output file exists
    if not output_path.exists():
        return True, False, "Output file does not exist"
    
    # Try to open as WAV file
    try:
        with wave.open(str(output_path), 'rb') as wav_file:
            # Extract audio parameters
            num_channels = wav_file.getnchannels()
            sample_rate = wav_file.getframerate()
            num_frames = wav_file.getnframes()
            sample_width = wav_file.getsampwidth()
            
            # Read audio data
            audio_data = wav_file.readframes(num_frames)
            
    except Exception as e:
        return True, False, f"Failed to open or read WAV file: {str(e)}"
    
    # Validate sample rate (CRITICAL: F5-TTS specific 24kHz requirement)
    expected_sample_rate = thresholds.get("sample_rate", 24000)
    if sample_rate != expected_sample_rate:
        comments.append(
            f"Sample rate is {sample_rate} Hz, expected exactly {expected_sample_rate} Hz. "
            f"F5-TTS outputs at 24kHz, not generic TTS rates like 16kHz or 22.05kHz."
        )
        return True, False, " ".join(comments)
    
    # Validate number of channels (must be mono)
    expected_channels = thresholds.get("num_channels", 1)
    if num_channels != expected_channels:
        comments.append(
            f"Audio has {num_channels} channel(s), expected {expected_channels} (mono)"
        )
        return True, False, " ".join(comments)
    
    # Calculate duration
    duration = num_frames / sample_rate
    
    # Validate duration range
    min_duration = thresholds.get("min_duration", 1.0)
    max_duration = thresholds.get("max_duration", 30.0)
    
    if duration < min_duration:
        comments.append(
            f"Audio duration {duration:.2f}s is below minimum {min_duration}s"
        )
        return True, False, " ".join(comments)
    
    if duration > max_duration:
        comments.append(
            f"Audio duration {duration:.2f}s exceeds maximum {max_duration}s"
        )
        return True, False, " ".join(comments)
    
    # Convert audio data to numpy array for RMS calculation
    try:
        if sample_width == 1:  # 8-bit
            audio_array = np.frombuffer(audio_data, dtype=np.uint8)
            audio_array = (audio_array.astype(np.float32) - 128) / 128.0
        elif sample_width == 2:  # 16-bit
            audio_array = np.frombuffer(audio_data, dtype=np.int16)
            audio_array = audio_array.astype(np.float32) / 32768.0
        elif sample_width == 3:  # 24-bit
            # Handle 24-bit audio
            audio_bytes = np.frombuffer(audio_data, dtype=np.uint8)
            audio_array = np.zeros(len(audio_bytes) // 3, dtype=np.int32)
            for i in range(len(audio_array)):
                audio_array[i] = (
                    audio_bytes[i*3] | 
                    (audio_bytes[i*3+1] << 8) | 
                    (audio_bytes[i*3+2] << 16)
                )
            # Sign extend
            audio_array = np.where(
                audio_array >= 0x800000,
                audio_array - 0x1000000,
                audio_array
            )
            audio_array = audio_array.astype(np.float32) / 8388608.0
        elif sample_width == 4:  # 32-bit
            audio_array = np.frombuffer(audio_data, dtype=np.int32)
            audio_array = audio_array.astype(np.float32) / 2147483648.0
        else:
            comments.append(f"Unsupported sample width: {sample_width} bytes")
            return True, False, " ".join(comments)
        
        # Handle multi-channel audio (interleaved)
        if num_channels > 1:
            audio_array = audio_array.reshape(-1, num_channels)
            audio_array = audio_array[:, 0]  # Take first channel
        
        # Calculate RMS energy
        rms = np.sqrt(np.mean(audio_array ** 2))
        
        # Validate RMS (audio should not be silent)
        min_rms = thresholds.get("min_rms", 0.001)
        if rms < min_rms:
            comments.append(
                f"Audio RMS {rms:.6f} is below minimum {min_rms}, "
                f"indicating silent or near-silent audio"
            )
            return True, False, " ".join(comments)
        
    except Exception as e:
        comments.append(f"Failed to analyze audio data: {str(e)}")
        return True, False, " ".join(comments)
    
    # All checks passed
    comments.append(
        f"Valid F5-TTS output: {sample_rate}Hz, {num_channels}ch, "
        f"{duration:.2f}s duration, RMS={rms:.4f}"
    )
    return True, True, " ".join(comments)


def main():
    parser = argparse.ArgumentParser(
        description="Validate F5-TTS synthesized speech output"
    )
    parser.add_argument("--output", required=True, help="Path to output audio file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    
    # Define thresholds from evaluation spec
    thresholds = {
        "sample_rate": 24000,
        "num_channels": 1,
        "min_duration": 1.0,
        "max_duration": 30.0,
        "min_rms": 0.001
    }
    
    # Validate the audio
    process_success, result_success, comments = validate_audio(output_path, thresholds)
    
    # Write result
    result_data = {
        "Process": process_success,
        "Result": result_success,
        "comments": comments
    }
    
    with open(result_path, "a") as f:
        f.write(json.dumps(result_data) + "\n")
    
    sys.exit(0)


if __name__ == "__main__":
    main()
