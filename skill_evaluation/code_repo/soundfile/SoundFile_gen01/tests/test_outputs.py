#!/usr/bin/env python3
"""
CLI validation script for SoundFile_gen01 task.
Validates sample-accurate audio extraction with exact frame count verification.
"""

import argparse
import json
import sys
import os


def main():
    parser = argparse.ArgumentParser(description="Validate audio segment extraction")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    args = parser.parse_args()

    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }

    try:
        # Check if output file exists
        if not os.path.exists(args.output):
            result["comments"] = f"Output file not found: {args.output}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Import soundfile for audio validation
        try:
            import soundfile as sf
            import numpy as np
        except ImportError:
            result["comments"] = "Required library 'soundfile' not available for validation"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Mark Process as True - file exists and can be attempted to open
        result["Process"] = True

        # Try to open and read the audio file
        try:
            data, samplerate = sf.read(args.output)
        except Exception as e:
            result["comments"] = f"Failed to open audio file: {str(e)}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Get audio file info for detailed validation
        try:
            info = sf.info(args.output)
        except Exception as e:
            result["comments"] = f"Failed to get audio file info: {str(e)}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        comments = []
        all_checks_passed = True

        # Check 1: Verify sample rate is exactly 44100 Hz
        expected_sample_rate = 44100
        if samplerate != expected_sample_rate:
            comments.append(f"Sample rate mismatch: expected {expected_sample_rate} Hz, got {samplerate} Hz")
            all_checks_passed = False

        # Check 2: Verify number of channels is 2
        expected_channels = 2
        if info.channels != expected_channels:
            comments.append(f"Channel count mismatch: expected {expected_channels}, got {info.channels}")
            all_checks_passed = False

        # Check 3: Verify bit depth is 16-bit PCM
        expected_subtype = "PCM_16"
        if info.subtype != expected_subtype:
            comments.append(f"Bit depth/format mismatch: expected {expected_subtype}, got {info.subtype}")
            all_checks_passed = False

        # Check 4: CRITICAL - Verify exact frame count for sample-accurate extraction
        # This is the key check that catches the skill gap pitfall
        # 0.10 seconds at 44100 Hz = exactly 4410 frames
        expected_frames = 4410
        actual_frames = info.frames
        if actual_frames != expected_frames:
            comments.append(
                f"Frame count mismatch (sample-accuracy check failed): "
                f"expected exactly {expected_frames} frames for 0.10s at 44100 Hz, "
                f"got {actual_frames} frames. This indicates improper frame-based indexing "
                f"or floating-point rounding errors in extraction."
            )
            all_checks_passed = False

        # Check 5: Verify duration is within tight bounds (secondary check)
        duration = info.duration
        duration_min = 0.0999
        duration_max = 0.1001
        if not (duration_min <= duration <= duration_max):
            comments.append(
                f"Duration out of range: expected {duration_min}-{duration_max}s, got {duration}s"
            )
            all_checks_passed = False

        # Check 6: Verify the audio is not silent (contains non-zero samples)
        if data.size > 0:
            max_amplitude = np.max(np.abs(data))
            if max_amplitude == 0:
                comments.append("Audio segment is completely silent (all samples are zero)")
                all_checks_passed = False
        else:
            comments.append("Audio data is empty")
            all_checks_passed = False

        # Set final result
        result["Result"] = all_checks_passed
        
        if all_checks_passed:
            result["comments"] = (
                f"All checks passed: {actual_frames} frames, {samplerate} Hz, "
                f"{info.channels} channels, {info.subtype} format, "
                f"duration {duration:.6f}s, non-silent content"
            )
        else:
            result["comments"] = "; ".join(comments)

    except Exception as e:
        result["Process"] = False
        result["Result"] = False
        result["comments"] = f"Unexpected error during validation: {str(e)}"

    # Write result to file
    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")

    sys.exit(0)


if __name__ == "__main__":
    main()
