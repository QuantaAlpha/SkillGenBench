#!/usr/bin/env python3
"""
CLI validation script for Remotion_gen03 task.
Validates stereo audio output with loudness meter in right channel.
"""

import argparse
import json
import sys
import wave
import struct
import numpy as np
from pathlib import Path


def compute_lufs(audio_samples, sample_rate):
    """
    Compute integrated LUFS (simplified approximation).
    Uses RMS-based calculation as a proxy for perceived loudness.
    """
    if len(audio_samples) == 0:
        return -float('inf')
    
    # Convert to float and normalize
    audio_float = audio_samples.astype(np.float64)
    
    # Compute RMS
    rms = np.sqrt(np.mean(audio_float ** 2))
    
    if rms == 0:
        return -float('inf')
    
    # Convert to dB (reference: full scale = 0 dB)
    db = 20 * np.log10(rms)
    
    # Approximate LUFS (simplified - real LUFS requires K-weighting)
    # This is a rough approximation for validation purposes
    lufs = db
    
    return lufs


def analyze_dynamic_variation(left_channel, right_channel, num_windows=5):
    """
    Check if right channel exhibits dynamic variation correlated with left channel.
    Returns correlation coefficient and whether it meets threshold.
    """
    if len(left_channel) < num_windows or len(right_channel) < num_windows:
        return 0.0, False
    
    window_size = len(left_channel) // num_windows
    
    left_loudness = []
    right_loudness = []
    
    for i in range(num_windows):
        start = i * window_size
        end = start + window_size
        
        left_window = left_channel[start:end]
        right_window = right_channel[start:end]
        
        # Compute RMS for each window
        left_rms = np.sqrt(np.mean(left_window.astype(np.float64) ** 2))
        right_rms = np.sqrt(np.mean(right_window.astype(np.float64) ** 2))
        
        left_loudness.append(left_rms)
        right_loudness.append(right_rms)
    
    # Check if right channel has variation
    right_std = np.std(right_loudness)
    if right_std < 1e-6:
        return 0.0, False
    
    # Compute correlation
    correlation = np.corrcoef(left_loudness, right_loudness)[0, 1]
    
    # Check if correlation is positive and significant
    return correlation, correlation > 0.3  # Relaxed threshold for dynamic correlation


def spectral_similarity(signal1, signal2, sample_rate):
    """
    Compute spectral similarity between two signals using FFT.
    Returns correlation coefficient of magnitude spectra.
    """
    if len(signal1) != len(signal2) or len(signal1) == 0:
        return 0.0
    
    # Compute FFT
    fft1 = np.fft.rfft(signal1.astype(np.float64))
    fft2 = np.fft.rfft(signal2.astype(np.float64))
    
    # Get magnitude spectra
    mag1 = np.abs(fft1)
    mag2 = np.abs(fft2)
    
    # Normalize
    if np.max(mag1) > 0:
        mag1 = mag1 / np.max(mag1)
    if np.max(mag2) > 0:
        mag2 = mag2 / np.max(mag2)
    
    # Compute correlation
    if np.std(mag1) > 0 and np.std(mag2) > 0:
        correlation = np.corrcoef(mag1, mag2)[0, 1]
        return correlation
    
    return 0.0


def main():
    parser = argparse.ArgumentParser(description='Validate Remotion loudness meter audio output')
    parser.add_argument('--output', required=True, help='Path to output audio file')
    parser.add_argument('--result', required=True, help='Path to result JSON file')
    parser.add_argument('--groundtruth', help='Path to reference input audio file')
    
    args = parser.parse_args()
    
    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }
    
    comments = []
    
    try:
        # Check if output file exists
        output_path = Path(args.output)
        if not output_path.exists():
            comments.append("Output file does not exist")
            result["comments"] = "; ".join(comments)
            with open(args.result, 'a') as f:
                f.write(json.dumps(result) + '\n')
            sys.exit(0)
        
        # Try to open as WAV file
        try:
            with wave.open(str(output_path), 'rb') as wav:
                num_channels = wav.getnchannels()
                sample_width = wav.getsampwidth()
                sample_rate = wav.getframerate()
                num_frames = wav.getnframes()
                duration_ms = (num_frames / sample_rate) * 1000
                
                # Read all frames
                frames = wav.readframes(num_frames)
        except Exception as e:
            comments.append(f"Failed to open as valid WAV file: {e}")
            result["comments"] = "; ".join(comments)
            with open(args.result, 'a') as f:
                f.write(json.dumps(result) + '\n')
            sys.exit(0)
        
        result["Process"] = True
        
        # Check sample rate
        if sample_rate != 48000:
            comments.append(f"Sample rate is {sample_rate}Hz, expected 48000Hz")
        
        # Check bit depth
        if sample_width != 2:  # 16-bit = 2 bytes
            comments.append(f"Bit depth is {sample_width*8}-bit, expected 16-bit")
        
        # Check number of channels
        if num_channels != 2:
            comments.append(f"Number of channels is {num_channels}, expected 2 (stereo)")
        
        # If we have reference audio, check duration matching
        if args.groundtruth:
            try:
                with wave.open(args.groundtruth, 'rb') as ref_wav:
                    ref_frames = ref_wav.getnframes()
                    ref_rate = ref_wav.getframerate()
                    ref_duration_ms = (ref_frames / ref_rate) * 1000
                    
                    duration_diff_ms = abs(duration_ms - ref_duration_ms)
                    if duration_diff_ms > 10:
                        comments.append(f"Duration mismatch: {duration_ms:.2f}ms vs reference {ref_duration_ms:.2f}ms (diff: {duration_diff_ms:.2f}ms, tolerance: 10ms)")
            except Exception as e:
                comments.append(f"Failed to read reference audio: {e}")
        
        # Parse audio data into channels
        if num_channels == 2 and sample_width == 2:
            # Unpack 16-bit stereo audio
            num_samples = len(frames) // (2 * num_channels)
            audio_data = struct.unpack(f'<{num_samples * num_channels}h', frames)
            
            # Separate into left and right channels
            left_channel = np.array(audio_data[0::2], dtype=np.int16)
            right_channel = np.array(audio_data[1::2], dtype=np.int16)
            
            # Check if left channel is non-silent
            left_rms = np.sqrt(np.mean(left_channel.astype(np.float64) ** 2))
            if left_rms < 100:  # Very low threshold for silence
                comments.append("Left channel appears to be silent or nearly silent")
            
            # Check if right channel is non-silent
            right_rms = np.sqrt(np.mean(right_channel.astype(np.float64) ** 2))
            if right_rms < 100:
                comments.append("Right channel appears to be silent or nearly silent")
            
            # Check if channels are distinct
            if len(left_channel) == len(right_channel):
                channel_diff = np.sum(np.abs(left_channel.astype(np.int32) - right_channel.astype(np.int32)))
                if channel_diff < 1000:
                    comments.append("Left and right channels appear to be identical or too similar")
            
            # CRITICAL: Check right channel peak LUFS normalization (skill gap validation)
            # This validates the Remotion-specific requirement for -3dB LUFS normalization
            right_lufs = compute_lufs(right_channel, sample_rate)
            expected_lufs = -3.0
            tolerance_db = 0.5
            
            if not np.isfinite(right_lufs):
                comments.append("Right channel LUFS could not be computed (silent or invalid)")
            elif abs(right_lufs - expected_lufs) > tolerance_db:
                comments.append(f"Right channel peak LUFS is {right_lufs:.2f}dB, expected {expected_lufs}dB ±{tolerance_db}dB (CRITICAL: loudness meter not normalized to -3dB LUFS as required)")
            
            # Check dynamic variation correlation
            correlation, has_variation = analyze_dynamic_variation(left_channel, right_channel, num_windows=5)
            if not has_variation:
                comments.append(f"Right channel does not exhibit sufficient dynamic variation correlated with left channel (correlation: {correlation:.3f})")
            
            # If we have reference, check spectral similarity of left channel
            if args.groundtruth:
                try:
                    with wave.open(args.groundtruth, 'rb') as ref_wav:
                        ref_channels = ref_wav.getnchannels()
                        ref_width = ref_wav.getsampwidth()
                        ref_rate = ref_wav.getframerate()
                        ref_frames_data = ref_wav.readframes(ref_wav.getnframes())
                        
                        if ref_width == 2:
                            ref_samples = len(ref_frames_data) // (2 * ref_channels)
                            ref_audio = struct.unpack(f'<{ref_samples * ref_channels}h', ref_frames_data)
                            
                            # Get first channel of reference
                            ref_channel = np.array(ref_audio[0::ref_channels], dtype=np.int16)
                            
                            # Compare spectral content
                            min_len = min(len(left_channel), len(ref_channel))
                            if min_len > 0:
                                similarity = spectral_similarity(left_channel[:min_len], ref_channel[:min_len], sample_rate)
                                if similarity < 0.7:
                                    comments.append(f"Left channel spectral similarity to input is low ({similarity:.3f}, expected >= 0.7)")
                except Exception as e:
                    comments.append(f"Could not compare spectral content with reference: {e}")
        
        # Determine overall result
        if len(comments) == 0:
            result["Result"] = True
            result["comments"] = "All validation checks passed"
        else:
            result["Result"] = False
            result["comments"] = "; ".join(comments)
    
    except Exception as e:
        result["Process"] = False
        result["Result"] = False
        result["comments"] = f"Unexpected error during validation: {e}"
    
    # Write result
    with open(args.result, 'a') as f:
        f.write(json.dumps(result) + '\n')
    
    sys.exit(0)


if __name__ == '__main__':
    main()
