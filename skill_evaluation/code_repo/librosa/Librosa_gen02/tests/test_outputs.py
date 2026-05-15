#!/usr/bin/env python3
"""
CLI validation script for Librosa_gen02: Pitch shift audio by 3 semitones.
"""

import argparse
import json
import sys
import numpy as np
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate pitch-shifted audio output")
    parser.add_argument("--output", required=True, help="Path to output audio file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", required=False, help="Path to input audio file")
    args = parser.parse_args()

    result = {"Process": False, "Result": False, "comments": ""}
    comments = []

    try:
        import librosa
        import soundfile as sf
        from scipy import signal
        
        output_path = Path(args.output)
        
        # Check output file exists
        if not output_path.exists():
            comments.append("Output file does not exist")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        result["Process"] = True
        
        # Load output audio
        try:
            y_output, sr_output = librosa.load(output_path, sr=None, mono=True)
        except Exception as e:
            comments.append(f"Failed to load output audio: {e}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check sample rate
        if sr_output != 22050:
            comments.append(f"Sample rate is {sr_output} Hz, expected 22050 Hz")
        
        # Check audio is not silent
        rms_energy = np.sqrt(np.mean(y_output**2))
        if rms_energy <= 0.001:
            comments.append(f"Audio is silent (RMS={rms_energy:.6f} <= 0.001)")
        
        # Load input audio if provided
        if args.groundtruth:
            groundtruth_path = Path(args.groundtruth)
            if not groundtruth_path.exists():
                comments.append("Groundtruth file does not exist")
                result["comments"] = "; ".join(comments)
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            try:
                y_input, sr_input = librosa.load(groundtruth_path, sr=None, mono=True)
            except Exception as e:
                comments.append(f"Failed to load input audio: {e}")
                result["comments"] = "; ".join(comments)
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            # Check duration matches input
            duration_input = len(y_input) / sr_input
            duration_output = len(y_output) / sr_output
            duration_diff = abs(duration_output - duration_input)
            
            if duration_diff > 0.01:
                comments.append(f"Duration mismatch: output={duration_output:.4f}s, input={duration_input:.4f}s, diff={duration_diff:.4f}s > 0.01s")
            
            # Check for silence padding at boundaries
            # Check first and last 5% of audio
            boundary_samples = int(0.05 * len(y_output))
            if boundary_samples > 0:
                start_rms = np.sqrt(np.mean(y_output[:boundary_samples]**2))
                end_rms = np.sqrt(np.mean(y_output[-boundary_samples:]**2))
                overall_rms = rms_energy
                
                # If boundary regions are significantly quieter, might indicate padding
                if start_rms < 0.1 * overall_rms or end_rms < 0.1 * overall_rms:
                    silence_ratio = (np.sum(np.abs(y_output) < 0.001) / len(y_output))
                    if silence_ratio > 0.05:
                        comments.append(f"Excessive silence detected (ratio={silence_ratio:.3f} > 0.05)")
            
            # Spectral analysis: Check pitch shift
            # Use FFT to find dominant frequencies
            def get_dominant_frequencies(audio, sr, n_peaks=5):
                """Extract dominant frequency peaks from audio."""
                # Use longer FFT for better frequency resolution
                n_fft = 8192
                fft = np.fft.rfft(audio, n=n_fft)
                magnitude = np.abs(fft)
                freqs = np.fft.rfftfreq(n_fft, 1/sr)
                
                # Find peaks in magnitude spectrum
                # Ignore very low frequencies (< 50 Hz) which might be noise
                valid_idx = freqs > 50
                valid_freqs = freqs[valid_idx]
                valid_mag = magnitude[valid_idx]
                
                # Find local maxima
                from scipy.signal import find_peaks
                peaks, properties = find_peaks(valid_mag, height=np.max(valid_mag) * 0.1, distance=10)
                
                if len(peaks) == 0:
                    return []
                
                # Sort by magnitude and take top n_peaks
                peak_heights = properties['peak_heights']
                sorted_indices = np.argsort(peak_heights)[::-1]
                top_peaks = peaks[sorted_indices[:min(n_peaks, len(peaks))]]
                
                return valid_freqs[top_peaks]
            
            input_freqs = get_dominant_frequencies(y_input, sr_input)
            output_freqs = get_dominant_frequencies(y_output, sr_output)
            
            if len(input_freqs) > 0 and len(output_freqs) > 0:
                # Expected pitch shift ratio: 2^(3/12) ≈ 1.189207
                expected_ratio = 2 ** (3 / 12)
                
                # Match input peaks to output peaks and compute ratios
                ratios = []
                for in_freq in input_freqs:
                    # Find closest output frequency
                    if len(output_freqs) > 0:
                        closest_out = output_freqs[np.argmin(np.abs(output_freqs - in_freq * expected_ratio))]
                        ratio = closest_out / in_freq
                        ratios.append(ratio)
                
                if ratios:
                    median_ratio = np.median(ratios)
                    ratio_error_percent = abs(median_ratio - expected_ratio) / expected_ratio * 100
                    
                    if ratio_error_percent > 5:
                        comments.append(f"Pitch shift ratio incorrect: measured={median_ratio:.4f}, expected={expected_ratio:.4f}, error={ratio_error_percent:.2f}% > 5%")
                else:
                    comments.append("Could not compute pitch shift ratio from spectral analysis")
            else:
                comments.append("Insufficient spectral peaks for pitch shift validation")
            
            # Temporal envelope correlation
            # Compute envelope using Hilbert transform or simple absolute value smoothing
            def compute_envelope(audio, sr, smooth_ms=10):
                """Compute temporal envelope of audio."""
                envelope = np.abs(audio)
                # Smooth with moving average
                window_samples = int(smooth_ms * sr / 1000)
                if window_samples > 1:
                    kernel = np.ones(window_samples) / window_samples
                    envelope = np.convolve(envelope, kernel, mode='same')
                return envelope
            
            # Resample to same length for correlation
            if len(y_input) != len(y_output):
                from scipy.interpolate import interp1d
                x_input = np.linspace(0, 1, len(y_input))
                x_output = np.linspace(0, 1, len(y_output))
                f = interp1d(x_input, y_input, kind='linear', fill_value='extrapolate')
                y_input_resampled = f(x_output)
            else:
                y_input_resampled = y_input
            
            env_input = compute_envelope(y_input_resampled, sr_output)
            env_output = compute_envelope(y_output, sr_output)
            
            # Compute correlation
            if len(env_input) == len(env_output) and np.std(env_input) > 0 and np.std(env_output) > 0:
                correlation = np.corrcoef(env_input, env_output)[0, 1]
                if correlation < 0.7:
                    comments.append(f"Temporal envelope correlation too low: {correlation:.3f} < 0.7")
            else:
                comments.append("Could not compute temporal envelope correlation")
        
        # If no comments, validation passed
        if not comments:
            result["Result"] = True
            result["comments"] = "All validation checks passed"
        else:
            result["Result"] = False
            result["comments"] = "; ".join(comments)
        
    except Exception as e:
        result["Process"] = False
        result["Result"] = False
        result["comments"] = f"Validation error: {str(e)}"
    
    # Write result
    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)

if __name__ == "__main__":
    main()
