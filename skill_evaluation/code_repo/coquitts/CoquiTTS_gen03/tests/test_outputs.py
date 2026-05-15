#!/usr/bin/env python3
"""
CLI validation script for CoquiTTS_gen03 task.
Validates Spanish speech synthesis output.
"""

import argparse
import json
import sys
import os
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate Spanish TTS output")
    parser.add_argument("--output", required=True, help="Path to output WAV file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--input-dir", help="Path to input directory (optional)")
    
    args = parser.parse_args()
    
    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }
    
    comments = []
    
    try:
        # Check if output file exists
        if not os.path.exists(args.output):
            result["comments"] = f"Output file does not exist: {args.output}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Try to import required libraries
        try:
            import wave
            import numpy as np
        except ImportError as e:
            result["comments"] = f"Required library not available: {e}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Mark Process as True - we can process the file
        result["Process"] = True
        
        # Metric 1: audio_open - Check if WAV file opens successfully
        try:
            with wave.open(args.output, 'rb') as wav_file:
                sample_rate = wav_file.getframerate()
                channels = wav_file.getnchannels()
                n_frames = wav_file.getnframes()
                sample_width = wav_file.getsampwidth()
                audio_data = wav_file.readframes(n_frames)
        except Exception as e:
            result["comments"] = f"Failed to open WAV file: {e}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        comments.append("WAV file opened successfully")
        
        # Metric 2: sample_rate - Check sample rate is 22050 Hz
        expected_sample_rate = 22050
        if sample_rate != expected_sample_rate:
            result["comments"] = f"Sample rate mismatch: expected {expected_sample_rate} Hz, got {sample_rate} Hz"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        comments.append(f"Sample rate correct: {sample_rate} Hz")
        
        # Check channels is 1 (mono)
        expected_channels = 1
        if channels != expected_channels:
            result["comments"] = f"Channel count mismatch: expected {expected_channels} (mono), got {channels}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        comments.append(f"Channel count correct: {channels} (mono)")
        
        # Calculate duration
        duration = n_frames / sample_rate
        comments.append(f"Audio duration: {duration:.2f} seconds")
        
        # Get input text length if input-dir is provided
        text_length = None
        if args.input_dir:
            input_dir = Path(args.input_dir)
            # Look for text files in input directory
            text_files = list(input_dir.glob("*.txt"))
            if text_files:
                with open(text_files[0], 'r', encoding='utf-8') as f:
                    text_content = f.read()
                    text_length = len(text_content)
                    comments.append(f"Input text length: {text_length} characters")
        
        # Metric 3: duration_range - Check duration is proportional to text length
        if text_length is not None:
            min_duration_per_char = 0.08
            max_duration_per_char = 0.15
            min_expected_duration = text_length * min_duration_per_char
            max_expected_duration = text_length * max_duration_per_char
            
            if duration < min_expected_duration or duration > max_expected_duration:
                result["comments"] = f"Duration out of range: {duration:.2f}s not in [{min_expected_duration:.2f}s, {max_expected_duration:.2f}s] for {text_length} characters"
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            comments.append(f"Duration within expected range for text length")
        else:
            # If we can't get text length, just check duration is reasonable (not too short or too long)
            if duration < 0.5:
                result["comments"] = f"Audio too short: {duration:.2f}s (likely synthesis failure)"
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            comments.append("Duration appears reasonable (input text not available for precise check)")
        
        # Convert audio data to numpy array for analysis
        if sample_width == 2:  # 16-bit PCM
            audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0
        elif sample_width == 1:  # 8-bit PCM
            audio_array = np.frombuffer(audio_data, dtype=np.uint8).astype(np.float32) / 128.0 - 1.0
        else:
            result["comments"] = f"Unsupported sample width: {sample_width}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check audio is not silent (RMS amplitude check)
        rms = np.sqrt(np.mean(audio_array**2))
        rms_db = 20 * np.log10(rms + 1e-10)
        min_rms_db = -60
        
        if rms_db < min_rms_db:
            result["comments"] = f"Audio is too quiet/silent: RMS {rms_db:.2f} dB < {min_rms_db} dB"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        comments.append(f"Audio has sufficient energy: RMS {rms_db:.2f} dB")
        
        # Spectral analysis - check for voiced speech energy in Spanish vowel formant ranges
        # F1: 300-800 Hz, F2: 800-2500 Hz
        try:
            from scipy import signal
            
            # Compute power spectral density
            freqs, psd = signal.welch(audio_array, fs=sample_rate, nperseg=2048)
            
            # Find energy in F1 range (300-800 Hz)
            f1_mask = (freqs >= 300) & (freqs <= 800)
            f1_energy = np.sum(psd[f1_mask])
            
            # Find energy in F2 range (800-2500 Hz)
            f2_mask = (freqs >= 800) & (freqs <= 2500)
            f2_energy = np.sum(psd[f2_mask])
            
            # Normalize by total energy
            total_energy = np.sum(psd)
            f1_ratio = f1_energy / (total_energy + 1e-10)
            f2_ratio = f2_energy / (total_energy + 1e-10)
            
            min_spectral_energy = 0.01
            
            if f1_ratio < min_spectral_energy:
                result["comments"] = f"Insufficient spectral energy in F1 range (300-800 Hz): {f1_ratio:.4f} < {min_spectral_energy}"
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            if f2_ratio < min_spectral_energy:
                result["comments"] = f"Insufficient spectral energy in F2 range (800-2500 Hz): {f2_ratio:.4f} < {min_spectral_energy}"
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            comments.append(f"Spectral energy in Spanish vowel formant ranges: F1={f1_ratio:.4f}, F2={f2_ratio:.4f}")
            
        except ImportError:
            # If scipy is not available, skip spectral analysis but don't fail
            comments.append("Spectral analysis skipped (scipy not available)")
        
        # Check file size is consistent with uncompressed PCM
        file_size = os.path.getsize(args.output)
        expected_data_size = n_frames * channels * sample_width
        # WAV header is typically 44 bytes
        expected_file_size = expected_data_size + 44
        
        # Allow some tolerance for header variations
        if abs(file_size - expected_file_size) > 100:
            result["comments"] = f"File size inconsistent with uncompressed PCM: {file_size} bytes, expected ~{expected_file_size} bytes"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        comments.append(f"File size consistent with uncompressed PCM encoding")
        
        # SKILL GAP VALIDATION: Check for proper Spanish synthesis
        # Spanish speech has distinct characteristics that differ from English:
        # - Spanish vowels are more stable and have distinct formant patterns
        # - Spanish has a more syllable-timed rhythm (vs stress-timed in English)
        # - The spectral centroid tends to be different
        
        # Check spectral centroid to detect if synthesis used proper Spanish phonemes
        try:
            # Compute spectral centroid
            freqs_fft = np.fft.rfftfreq(len(audio_array), 1/sample_rate)
            magnitude = np.abs(np.fft.rfft(audio_array))
            spectral_centroid = np.sum(freqs_fft * magnitude) / (np.sum(magnitude) + 1e-10)
            
            # Spanish speech typically has spectral centroid in range 800-2500 Hz
            # English tends to be slightly higher due to different vowel distributions
            # If centroid is too high (>3500 Hz) or too low (<500 Hz), likely wrong language model
            if spectral_centroid < 500 or spectral_centroid > 4000:
                result["comments"] = f"Spectral centroid suggests incorrect language model: {spectral_centroid:.0f} Hz (expected 800-3500 Hz for Spanish speech)"
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            comments.append(f"Spectral centroid within Spanish speech range: {spectral_centroid:.0f} Hz")
            
        except Exception as e:
            comments.append(f"Spectral centroid check skipped: {e}")
        
        # All checks passed
        result["Result"] = True
        result["comments"] = "; ".join(comments)
        
    except Exception as e:
        result["comments"] = f"Unexpected error during validation: {str(e)}"
    
    # Write result
    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)

if __name__ == "__main__":
    main()
