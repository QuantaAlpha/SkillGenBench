#!/usr/bin/env python3
"""
CLI validation script for MoviePy_gen02: synchronized audiovisual fade-in/fade-out
"""

import argparse
import json
import sys
import os
import subprocess
import tempfile
import numpy as np
from pathlib import Path


def check_video_codecs(video_path):
    """Check if video uses H.264 and audio uses AAC codecs."""
    try:
        cmd = [
            'ffprobe', '-v', 'error',
            '-select_streams', 'v:0',
            '-show_entries', 'stream=codec_name',
            '-of', 'default=noprint_wrappers=1:nokey=1',
            str(video_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        video_codec = result.stdout.strip().lower()
        
        cmd = [
            'ffprobe', '-v', 'error',
            '-select_streams', 'a:0',
            '-show_entries', 'stream=codec_name',
            '-of', 'default=noprint_wrappers=1:nokey=1',
            str(video_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        audio_codec = result.stdout.strip().lower()
        
        return video_codec, audio_codec
    except Exception as e:
        return None, None


def get_video_duration(video_path):
    """Get video duration in seconds."""
    try:
        cmd = [
            'ffprobe', '-v', 'error',
            '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1',
            str(video_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return float(result.stdout.strip())
    except Exception as e:
        return None


def extract_audio_rms(video_path, start_time, duration):
    """Extract audio segment and compute RMS amplitude."""
    try:
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
            tmp_path = tmp.name
        
        cmd = [
            'ffmpeg', '-v', 'error', '-y',
            '-i', str(video_path),
            '-ss', str(start_time),
            '-t', str(duration),
            '-vn', '-acodec', 'pcm_s16le',
            '-ar', '44100', '-ac', '1',
            tmp_path
        ]
        subprocess.run(cmd, capture_output=True, timeout=30, check=True)
        
        # Read WAV file
        with open(tmp_path, 'rb') as f:
            f.seek(44)  # Skip WAV header
            audio_data = np.frombuffer(f.read(), dtype=np.int16)
        
        os.unlink(tmp_path)
        
        if len(audio_data) == 0:
            return 0.0
        
        # Compute RMS
        rms = np.sqrt(np.mean(audio_data.astype(np.float64) ** 2)) / 32768.0
        return rms
    except Exception as e:
        return None


def extract_frame_luminance(video_path, time_sec):
    """Extract a frame at given time and compute average luminance."""
    try:
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
            tmp_path = tmp.name
        
        cmd = [
            'ffmpeg', '-v', 'error', '-y',
            '-ss', str(time_sec),
            '-i', str(video_path),
            '-frames:v', '1',
            '-f', 'image2',
            tmp_path
        ]
        subprocess.run(cmd, capture_output=True, timeout=30, check=True)
        
        # Read image and compute luminance
        from PIL import Image
        img = Image.open(tmp_path).convert('L')  # Convert to grayscale
        pixels = np.array(img)
        luminance = np.mean(pixels)
        
        os.unlink(tmp_path)
        return luminance
    except Exception as e:
        return None


def main():
    parser = argparse.ArgumentParser(description='Validate MoviePy fade task output')
    parser.add_argument('--output', required=True, help='Path to output video file')
    parser.add_argument('--result', required=True, help='Path to result JSON file')
    parser.add_argument('--groundtruth', help='Path to groundtruth file (not used)')
    parser.add_argument('--groundtruth-dir', help='Path to groundtruth directory (not used)')
    parser.add_argument('--input-dir', help='Path to input directory (not used)')
    
    args = parser.parse_args()
    
    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }
    
    comments = []
    
    # Check if output file exists
    if not os.path.exists(args.output):
        result["comments"] = "Output file does not exist"
        with open(args.result, 'a') as f:
            f.write(json.dumps(result) + '\n')
        sys.exit(0)
    
    # Check if file is readable and is MP4
    if not args.output.lower().endswith('.mp4'):
        result["comments"] = "Output file is not an MP4 file"
        with open(args.result, 'a') as f:
            f.write(json.dumps(result) + '\n')
        sys.exit(0)
    
    result["Process"] = True
    
    # Check video codecs
    video_codec, audio_codec = check_video_codecs(args.output)
    if video_codec is None or audio_codec is None:
        comments.append("Failed to read video/audio codec information")
        result["comments"] = "; ".join(comments)
        with open(args.result, 'a') as f:
            f.write(json.dumps(result) + '\n')
        sys.exit(0)
    
    if video_codec != 'h264':
        comments.append(f"Video codec is {video_codec}, expected h264")
    
    if audio_codec != 'aac':
        comments.append(f"Audio codec is {audio_codec}, expected aac")
    
    # Get video duration
    duration = get_video_duration(args.output)
    if duration is None:
        comments.append("Failed to read video duration")
        result["comments"] = "; ".join(comments)
        with open(args.result, 'a') as f:
            f.write(json.dumps(result) + '\n')
        sys.exit(0)
    
    # Check fade-in (first 2 seconds)
    # Sample at 0.25s (should be dark and quiet)
    start_luminance = extract_frame_luminance(args.output, 0.25)
    start_audio_rms = extract_audio_rms(args.output, 0.0, 0.5)
    
    if start_luminance is None:
        comments.append("Failed to extract start frame luminance")
    elif start_luminance > 30:
        comments.append(f"Start luminance too high: {start_luminance:.1f} (expected <= 30)")
    
    if start_audio_rms is None:
        comments.append("Failed to extract start audio RMS")
    elif start_audio_rms > 0.05:
        comments.append(f"Start audio RMS too high: {start_audio_rms:.3f} (expected <= 0.05) - audio fade-in missing")
    
    # Check fade-out (last 2 seconds)
    # Sample at duration - 0.25s (should be dark and quiet)
    end_luminance = extract_frame_luminance(args.output, duration - 0.25)
    end_audio_rms = extract_audio_rms(args.output, duration - 0.5, 0.5)
    
    if end_luminance is None:
        comments.append("Failed to extract end frame luminance")
    elif end_luminance > 30:
        comments.append(f"End luminance too high: {end_luminance:.1f} (expected <= 30)")
    
    if end_audio_rms is None:
        comments.append("Failed to extract end audio RMS")
    elif end_audio_rms > 0.05:
        comments.append(f"End audio RMS too high: {end_audio_rms:.3f} (expected <= 0.05) - audio fade-out missing")
    
    # Check middle section (should have normal levels)
    middle_time = duration / 2.0
    middle_luminance = extract_frame_luminance(args.output, middle_time)
    middle_audio_rms = extract_audio_rms(args.output, middle_time - 0.25, 0.5)
    
    if middle_luminance is None:
        comments.append("Failed to extract middle frame luminance")
    elif middle_luminance < 80:
        comments.append(f"Middle luminance too low: {middle_luminance:.1f} (expected >= 80)")
    
    if middle_audio_rms is None:
        comments.append("Failed to extract middle audio RMS")
    elif middle_audio_rms < 0.15:
        comments.append(f"Middle audio RMS too low: {middle_audio_rms:.3f} (expected >= 0.15)")
    
    # Determine overall result
    if len(comments) == 0:
        result["Result"] = True
        result["comments"] = "All checks passed: synchronized audiovisual fades detected"
    else:
        result["Result"] = False
        result["comments"] = "; ".join(comments)
    
    with open(args.result, 'a') as f:
        f.write(json.dumps(result) + '\n')
    
    sys.exit(0)


if __name__ == '__main__':
    main()
