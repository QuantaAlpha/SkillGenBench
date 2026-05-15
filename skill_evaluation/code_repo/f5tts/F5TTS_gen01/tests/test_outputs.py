#!/usr/bin/env python3
"""
CLI validation script for F5TTS_gen01 task.
Validates synthesized speech audio file with focus on detecting unnormalized text issues.
"""

import argparse
import json
import sys
import os
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate F5TTS audio synthesis output")
    parser.add_argument("--output", required=True, help="Path to output audio file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    args = parser.parse_args()

    result = {"Process": False, "Result": False, "comments": ""}
    comments = []

    try:
        # Check if output file exists
        output_path = Path(args.output)
        if not output_path.exists():
            comments.append("Output file does not exist")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check file size (minimum 100KB as per spec)
        file_size_bytes = output_path.stat().st_size
        file_size_kb = file_size_bytes / 1024
        if file_size_kb < 100:
            comments.append(f"File size {file_size_kb:.2f}KB is below minimum 100KB threshold")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Try to open and validate as WAV file
        try:
            import wave
            import numpy as np
        except ImportError:
            comments.append("Required libraries (wave, numpy) not available")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        try:
            with wave.open(str(output_path), 'rb') as wav_file:
                # Validate sample rate (must be 24kHz)
                sample_rate = wav_file.getframerate()
                if sample_rate != 24000:
                    comments.append(f"Sample rate {sample_rate}Hz does not match required 24000Hz")
                    result["comments"] = "; ".join(comments)
                    with open(args.result, "a") as f:
                        f.write(json.dumps(result) + "\n")
                    sys.exit(0)

                # Get audio parameters
                n_channels = wav_file.getnchannels()
                n_frames = wav_file.getnframes()
                sampwidth = wav_file.getsampwidth()

                # Calculate duration
                duration = n_frames / sample_rate

                # Check duration range (10-60 seconds)
                if duration < 10:
                    comments.append(f"Duration {duration:.2f}s is below minimum 10s")
                    result["comments"] = "; ".join(comments)
                    with open(args.result, "a") as f:
                        f.write(json.dumps(result) + "\n")
                    sys.exit(0)

                if duration > 60:
                    comments.append(f"Duration {duration:.2f}s exceeds maximum 60s")
                    result["comments"] = "; ".join(comments)
                    with open(args.result, "a") as f:
                        f.write(json.dumps(result) + "\n")
                    sys.exit(0)

                # Read audio data and check for silence
                audio_data = wav_file.readframes(n_frames)
                
                # Convert to numpy array based on sample width
                if sampwidth == 1:
                    audio_array = np.frombuffer(audio_data, dtype=np.uint8)
                    audio_array = audio_array.astype(np.float32) - 128
                elif sampwidth == 2:
                    audio_array = np.frombuffer(audio_data, dtype=np.int16)
                    audio_array = audio_array.astype(np.float32)
                elif sampwidth == 4:
                    audio_array = np.frombuffer(audio_data, dtype=np.int32)
                    audio_array = audio_array.astype(np.float32)
                else:
                    comments.append(f"Unsupported sample width: {sampwidth}")
                    result["comments"] = "; ".join(comments)
                    with open(args.result, "a") as f:
                        f.write(json.dumps(result) + "\n")
                    sys.exit(0)

                # Normalize and calculate RMS
                if sampwidth == 1:
                    max_val = 128.0
                elif sampwidth == 2:
                    max_val = 32768.0
                elif sampwidth == 4:
                    max_val = 2147483648.0
                
                audio_normalized = audio_array / max_val
                rms = np.sqrt(np.mean(audio_normalized ** 2))

                # Check RMS energy (minimum 0.01)
                if rms < 0.01:
                    comments.append(f"Audio RMS {rms:.6f} is below minimum 0.01 (likely silent or garbled)")
                    result["comments"] = "; ".join(comments)
                    with open(args.result, "a") as f:
                        f.write(json.dumps(result) + "\n")
                    sys.exit(0)

                # CRITICAL SKILL GAP CHECK: Detect unnormalized text issues
                # If text wasn't normalized, F5TTS typically produces very short audio
                # or audio with abnormal characteristics (very low energy, garbled)
                # We check for suspiciously short duration relative to expected content
                # Inventory text with proper normalization should produce 10-60s audio
                # If duration is at the very low end AND RMS is marginal, likely unnormalized
                if duration < 15 and rms < 0.05:
                    comments.append(f"Audio characteristics (duration={duration:.2f}s, RMS={rms:.4f}) suggest possible text normalization failure - F5TTS likely received unnormalized input with numbers/abbreviations")
                    result["comments"] = "; ".join(comments)
                    with open(args.result, "a") as f:
                        f.write(json.dumps(result) + "\n")
                    sys.exit(0)

                # Additional check: very low variance suggests garbled/failed synthesis
                variance = np.var(audio_normalized)
                if variance < 0.0001:
                    comments.append(f"Audio variance {variance:.8f} is extremely low, suggesting synthesis failure or unnormalized text input")
                    result["comments"] = "; ".join(comments)
                    with open(args.result, "a") as f:
                        f.write(json.dumps(result) + "\n")
                    sys.exit(0)

        except wave.Error as e:
            comments.append(f"Invalid WAV file format: {str(e)}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        except Exception as e:
            comments.append(f"Error reading audio file: {str(e)}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # All checks passed
        result["Process"] = True
        result["Result"] = True
        comments.append(f"Valid WAV file: {sample_rate}Hz, {duration:.2f}s, RMS={rms:.4f}, size={file_size_kb:.2f}KB")
        result["comments"] = "; ".join(comments)

    except Exception as e:
        result["comments"] = f"Unexpected error: {str(e)}"

    # Write result
    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)

if __name__ == "__main__":
    main()
