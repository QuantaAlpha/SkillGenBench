#!/usr/bin/env python3
"""
CLI validation script for SoundFile_gen03 task.
Validates that output.wav is a mono WAV file with correct properties.
"""

import argparse
import json
import sys
import os

def main():
    parser = argparse.ArgumentParser(description="Validate SoundFile_gen03 output")
    parser.add_argument("--output", required=True, help="Path to output.wav")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to input reference file")
    args = parser.parse_args()

    result = {"Process": False, "Result": False, "comments": ""}
    comments = []

    try:
        # Check if output file exists
        if not os.path.exists(args.output):
            comments.append("Output file does not exist")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Import soundfile
        try:
            import soundfile as sf
        except ImportError:
            comments.append("soundfile library not available")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Mark process as successful (file exists and can be checked)
        result["Process"] = True

        # Read output file
        try:
            output_data, output_sr = sf.read(args.output, always_2d=True)
            output_info = sf.info(args.output)
        except Exception as e:
            comments.append(f"Failed to read output file: {str(e)}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check if output has exactly 1 channel
        if output_info.channels != 1:
            comments.append(f"Expected 1 channel, got {output_info.channels}")
        
        # Verify output is mono by checking data shape
        if output_data.ndim == 2 and output_data.shape[1] != 1:
            comments.append(f"Output data has {output_data.shape[1]} channels instead of 1")

        # Check sample rate matches expected (44100 Hz)
        expected_sample_rate = 44100
        if output_info.samplerate != expected_sample_rate:
            comments.append(f"Expected sample rate {expected_sample_rate} Hz, got {output_info.samplerate} Hz")

        # Check that audio data is non-zero
        import numpy as np
        if np.all(output_data == 0):
            comments.append("Output contains only zero audio data")

        # Check minimum duration
        min_duration = 0.01
        output_duration = len(output_data) / output_info.samplerate
        if output_duration < min_duration:
            comments.append(f"Output duration {output_duration:.6f}s is less than minimum {min_duration}s")

        # If groundtruth is provided, compare metadata and properties
        if args.groundtruth and os.path.exists(args.groundtruth):
            try:
                input_data, input_sr = sf.read(args.groundtruth, always_2d=True)
                input_info = sf.info(args.groundtruth)

                # Check sample rate matches input
                if output_info.samplerate != input_info.samplerate:
                    comments.append(f"Sample rate mismatch: input={input_info.samplerate}, output={output_info.samplerate}")

                # Check duration matches within 1 sample tolerance
                input_samples = len(input_data)
                output_samples = len(output_data)
                sample_diff = abs(output_samples - input_samples)
                if sample_diff > 1:
                    comments.append(f"Duration mismatch: input={input_samples} samples, output={output_samples} samples, diff={sample_diff}")

                # Check PCM subtype matches input
                if output_info.subtype != input_info.subtype:
                    comments.append(f"PCM subtype mismatch: input={input_info.subtype}, output={output_info.subtype}")

                # CRITICAL: Verify mono conversion correctness
                # If input is stereo/multi-channel, output should be averaged
                # If input is mono, output should be identical
                if input_info.channels == 1:
                    # Input is mono - output should be identical (or very close due to float precision)
                    # Check if data is essentially the same
                    input_flat = input_data.flatten()
                    output_flat = output_data.flatten()
                    if len(input_flat) == len(output_flat):
                        max_diff = np.max(np.abs(input_flat - output_flat))
                        # Allow small floating point differences
                        if max_diff > 1e-6:
                            comments.append(f"Mono input not preserved correctly: max difference={max_diff}")
                elif input_info.channels > 1:
                    # Input is multi-channel - output should be channel average
                    # Verify the averaging was done correctly
                    expected_mono = np.mean(input_data, axis=1, keepdims=True)
                    output_reshaped = output_data.reshape(-1, 1)
                    
                    if len(expected_mono) == len(output_reshaped):
                        max_diff = np.max(np.abs(expected_mono - output_reshaped))
                        # Allow small floating point differences
                        if max_diff > 1e-5:
                            comments.append(f"Channel averaging incorrect: max difference={max_diff}")
                    else:
                        comments.append(f"Length mismatch after averaging: expected={len(expected_mono)}, got={len(output_reshaped)}")

            except Exception as e:
                comments.append(f"Failed to compare with groundtruth: {str(e)}")

        # Determine final result
        if len(comments) == 0:
            result["Result"] = True
            result["comments"] = "All checks passed"
        else:
            result["Result"] = False
            result["comments"] = "; ".join(comments)

    except Exception as e:
        result["Process"] = False
        result["Result"] = False
        result["comments"] = f"Unexpected error: {str(e)}"

    # Write result
    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")

    sys.exit(0)

if __name__ == "__main__":
    main()
