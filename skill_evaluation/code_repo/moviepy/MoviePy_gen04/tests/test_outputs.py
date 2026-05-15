#!/usr/bin/env python3
"""
CLI validation script for MoviePy_gen04: Fade-in/Fade-out video effect
"""

import argparse
import json
import sys
import os
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate fade-in/fade-out video output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to groundtruth file (not used)")
    parser.add_argument("--groundtruth-dir", help="Path to groundtruth directory (not used)")
    parser.add_argument("--input-dir", help="Path to input directory (not used)")
    
    args = parser.parse_args()
    
    result = {"Process": False, "Result": False, "comments": ""}
    comments = []
    
    try:
        # Check if output file exists
        output_path = Path(args.output)
        if not output_path.exists():
            comments.append(f"Output file {args.output} does not exist")
            result["comments"] = "; ".join(comments)
            write_result(args.result, result)
            sys.exit(0)
        
        if not output_path.is_file():
            comments.append(f"Output path {args.output} is not a file")
            result["comments"] = "; ".join(comments)
            write_result(args.result, result)
            sys.exit(0)
        
        # Check filename
        if output_path.name != "faded_output.mp4":
            comments.append(f"Output filename is {output_path.name}, expected faded_output.mp4")
            result["comments"] = "; ".join(comments)
            write_result(args.result, result)
            sys.exit(0)
        
        result["Process"] = True
        
        # Import video processing libraries
        try:
            import cv2
            import numpy as np
        except ImportError as e:
            comments.append(f"Failed to import required libraries: {e}")
            result["comments"] = "; ".join(comments)
            write_result(args.result, result)
            sys.exit(0)
        
        # Open video file
        cap = cv2.VideoCapture(str(output_path))
        if not cap.isOpened():
            comments.append("Failed to open video file with OpenCV")
            result["comments"] = "; ".join(comments)
            write_result(args.result, result)
            sys.exit(0)
        
        # Get video properties
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps if fps > 0 else 0
        
        if duration < 4.0:
            comments.append(f"Video duration {duration:.2f}s is too short for 2s fade-in and 2s fade-out")
            cap.release()
            result["comments"] = "; ".join(comments)
            write_result(args.result, result)
            sys.exit(0)
        
        # Define sample times for fade-in and fade-out
        fade_in_times = [0.0, 1.0, 2.0]
        fade_out_times = [duration - 2.0, duration - 1.0, duration - 0.05]  # Use 0.05 instead of 0.0 to avoid edge case
        
        # Extract frames and compute mean intensities
        fade_in_intensities = []
        fade_out_intensities = []
        
        # Sample fade-in frames
        for t in fade_in_times:
            frame_num = int(t * fps)
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
            ret, frame = cap.read()
            if not ret:
                comments.append(f"Failed to read frame at {t}s for fade-in check")
                cap.release()
                result["comments"] = "; ".join(comments)
                write_result(args.result, result)
                sys.exit(0)
            
            # Convert to grayscale and compute mean intensity
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            mean_intensity = np.mean(gray)
            fade_in_intensities.append(mean_intensity)
        
        # Sample fade-out frames
        for t in fade_out_times:
            frame_num = int(t * fps)
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
            ret, frame = cap.read()
            if not ret:
                comments.append(f"Failed to read frame at {t}s for fade-out check")
                cap.release()
                result["comments"] = "; ".join(comments)
                write_result(args.result, result)
                sys.exit(0)
            
            # Convert to grayscale and compute mean intensity
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            mean_intensity = np.mean(gray)
            fade_out_intensities.append(mean_intensity)
        
        cap.release()
        
        # Validate fade-in: should show monotonic increase
        # Frame at 0.0s should be near-black (< 10)
        if fade_in_intensities[0] > 10:
            comments.append(f"Fade-in start frame (0.0s) mean intensity {fade_in_intensities[0]:.1f} exceeds threshold 10")
        
        # Frame at 1.0s should be approximately 50% brightness (80-170)
        if not (80 <= fade_in_intensities[1] <= 170):
            comments.append(f"Fade-in mid frame (1.0s) mean intensity {fade_in_intensities[1]:.1f} outside range [80, 170]")
        
        # Frame at 2.0s should be near full brightness (>= 200)
        if fade_in_intensities[2] < 200:
            comments.append(f"Fade-in end frame (2.0s) mean intensity {fade_in_intensities[2]:.1f} below threshold 200")
        
        # Check monotonic increase in fade-in
        if not (fade_in_intensities[0] < fade_in_intensities[1] < fade_in_intensities[2]):
            comments.append(f"Fade-in does not show monotonic brightness increase: {fade_in_intensities}")
        
        # Validate fade-out: should show monotonic decrease
        # Frame at (duration-2.0)s should be near full brightness (>= 200)
        if fade_out_intensities[0] < 200:
            comments.append(f"Fade-out start frame (duration-2.0s) mean intensity {fade_out_intensities[0]:.1f} below threshold 200")
        
        # Frame at (duration-1.0)s should be approximately 50% brightness (80-170)
        if not (80 <= fade_out_intensities[1] <= 170):
            comments.append(f"Fade-out mid frame (duration-1.0s) mean intensity {fade_out_intensities[1]:.1f} outside range [80, 170]")
        
        # Frame at end should be near-black (< 10)
        if fade_out_intensities[2] > 10:
            comments.append(f"Fade-out end frame mean intensity {fade_out_intensities[2]:.1f} exceeds threshold 10")
        
        # Check monotonic decrease in fade-out
        if not (fade_out_intensities[0] > fade_out_intensities[1] > fade_out_intensities[2]):
            comments.append(f"Fade-out does not show monotonic brightness decrease: {fade_out_intensities}")
        
        # Check for audio track
        try:
            import subprocess
            # Use ffprobe to check for audio stream
            cmd = [
                'ffprobe', '-v', 'error', '-select_streams', 'a:0',
                '-show_entries', 'stream=codec_type,duration,nb_samples',
                '-of', 'json', str(output_path)
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            if proc.returncode == 0:
                probe_data = json.loads(proc.stdout)
                if 'streams' in probe_data and len(probe_data['streams']) > 0:
                    audio_stream = probe_data['streams'][0]
                    # Check if audio has samples
                    nb_samples = audio_stream.get('nb_samples', '0')
                    try:
                        sample_count = int(nb_samples)
                        if sample_count < 1000:
                            comments.append(f"Audio track has insufficient samples: {sample_count}")
                    except (ValueError, TypeError):
                        # nb_samples might not be available, check duration instead
                        audio_duration = audio_stream.get('duration')
                        if audio_duration is None or float(audio_duration) < 0.1:
                            comments.append("Audio track appears to be empty or too short")
                else:
                    comments.append("No audio stream found in output video")
            else:
                comments.append("Could not verify audio track presence with ffprobe")
        except (subprocess.TimeoutExpired, FileNotFoundError, json.JSONDecodeError) as e:
            comments.append(f"Audio verification failed: {e}")
        
        # CRITICAL SKILL GAP CHECK:
        # Verify that fade effects are applied with proper timing (absolute seconds, not percentages)
        # and that transitions are smooth (no abrupt jumps).
        # We check this by ensuring the mid-point intensities are within expected ranges,
        # which would fail if percentage-based timing or incorrect filter order was used.
        
        # Additional check: verify smooth transition by checking intermediate frames
        # Sample a few more frames during fade-in to detect abrupt jumps
        cap = cv2.VideoCapture(str(output_path))
        intermediate_times = [0.5, 1.5]
        intermediate_intensities = []
        
        for t in intermediate_times:
            frame_num = int(t * fps)
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
            ret, frame = cap.read()
            if ret:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                mean_intensity = np.mean(gray)
                intermediate_intensities.append(mean_intensity)
        
        cap.release()
        
        # Check that intermediate frames follow smooth progression
        if len(intermediate_intensities) == 2:
            # At 0.5s, intensity should be between 0s and 1s values
            if not (fade_in_intensities[0] < intermediate_intensities[0] < fade_in_intensities[1]):
                comments.append(f"Fade-in transition not smooth at 0.5s: intensity {intermediate_intensities[0]:.1f} not between {fade_in_intensities[0]:.1f} and {fade_in_intensities[1]:.1f}")
            
            # At 1.5s, intensity should be between 1s and 2s values
            if not (fade_in_intensities[1] < intermediate_intensities[1] < fade_in_intensities[2]):
                comments.append(f"Fade-in transition not smooth at 1.5s: intensity {intermediate_intensities[1]:.1f} not between {fade_in_intensities[1]:.1f} and {fade_in_intensities[2]:.1f}")
        
        # Determine final result
        if len(comments) == 0:
            result["Result"] = True
            result["comments"] = "All validation checks passed"
        else:
            result["Result"] = False
            result["comments"] = "; ".join(comments)
    
    except Exception as e:
        result["Process"] = False
        result["Result"] = False
        result["comments"] = f"Validation error: {str(e)}"
    
    write_result(args.result, result)
    sys.exit(0)


def write_result(result_path, result):
    """Write result JSON to file"""
    with open(result_path, 'a') as f:
        f.write(json.dumps(result) + '\n')


if __name__ == "__main__":
    main()
