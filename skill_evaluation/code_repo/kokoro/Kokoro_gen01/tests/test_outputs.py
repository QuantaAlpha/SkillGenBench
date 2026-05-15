#!/usr/bin/env python3
"""
CLI validation script for Kokoro_gen01 task.
Validates that the output is a mono WAV at 24000 Hz with time-stretched speech.
"""

import argparse
import json
import sys
import wave
import numpy as np
from pathlib import Path


def compute_rms_db(audio_data):
    """Compute RMS in dB."""
    rms = np.sqrt(np.mean(audio_data.astype(np.float64) ** 2))
    if rms > 0:
        return 20 * np.log10(rms / 32768.0)  # Normalize to 16-bit range
    return -np.inf


def synthesize_reference_audio(input_text):
    """
    Synthesize reference audio at normal speed using Kokoro.
    Returns duration in seconds, or None if synthesis fails.
    """
    try:
        import kokoro
        import tempfile
        import os
        
        # Create a temporary file for reference synthesis
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
            tmp_path = tmp.name
        
        try:
            # Synthesize at normal speed with male American English voice
            # Using default parameters (no speed modification)
            samples, sample_rate = kokoro.generate(
                input_text,
                voice='af_sky',  # Male American English voice
                speed=1.0,
                lang='en-us'
            )
            
            # Save to temporary WAV file
            import scipy.io.wavfile
            scipy.io.wavfile.write(tmp_path, sample_rate, samples)
            
            # Read back to get duration
            with wave.open(tmp_path, 'rb') as wf:
                frames = wf.getnframes()
                rate = wf.getframerate()
                duration = frames / float(rate)
            
            return duration
        finally:
            # Clean up temporary file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    except Exception as e:
        # If we can't synthesize reference, return None
        # The test will still validate other aspects
        return None


def main():
    parser = argparse.ArgumentParser(description='Validate Kokoro_gen01 output')
    parser.add_argument('--output', required=True, help='Path to output file')
    parser.add_argument('--result', required=True, help='Path to result JSON file')
    parser.add_argument('--input-dir', help='Path to input directory')
    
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
            with wave.open(str(output_path), 'rb') as wf:
                channels = wf.getnchannels()
                sample_rate = wf.getframerate()
                n_frames = wf.getnframes()
                sampwidth = wf.getsampwidth()
                
                # Read audio data
                audio_bytes = wf.readframes(n_frames)
                
                # Convert to numpy array
                if sampwidth == 2:
                    audio_data = np.frombuffer(audio_bytes, dtype=np.int16)
                elif sampwidth == 1:
                    audio_data = np.frombuffer(audio_bytes, dtype=np.uint8)
                else:
                    audio_data = np.frombuffer(audio_bytes, dtype=np.int32)
                
                # Handle multi-channel audio
                if channels > 1:
                    audio_data = audio_data.reshape(-1, channels)
                    audio_data = audio_data[:, 0]  # Take first channel for analysis
                
        except Exception as e:
            comments.append(f"Failed to open as WAV file: {str(e)}")
            result["comments"] = "; ".join(comments)
            with open(args.result, 'a') as f:
                f.write(json.dumps(result) + '\n')
            sys.exit(0)
        
        result["Process"] = True
        
        # Validate channels (must be mono)
        if channels != 1:
            comments.append(f"Expected mono (1 channel), got {channels} channels")
        
        # Validate sample rate (must be exactly 24000 Hz)
        if sample_rate != 24000:
            comments.append(f"Expected sample rate 24000 Hz, got {sample_rate} Hz")
        
        # Calculate duration
        duration = n_frames / float(sample_rate)
        
        # Validate duration range
        if duration < 5.0:
            comments.append(f"Duration {duration:.2f}s is below minimum 5.0s")
        elif duration > 120.0:
            comments.append(f"Duration {duration:.2f}s exceeds maximum 120.0s")
        
        # Validate non-silent audio (RMS check)
        rms_db = compute_rms_db(audio_data)
        if rms_db < -60.0:
            comments.append(f"Audio is too quiet (RMS: {rms_db:.2f} dB, minimum: -60.0 dB)")
        
        # CRITICAL: Validate time-stretching (skill gap check)
        # Read input text to synthesize reference
        input_text = None
        if args.input_dir:
            input_file = Path(args.input_dir) / "Kokoro_gen01_input.txt"
            if input_file.exists():
                with open(input_file, 'r', encoding='utf-8') as f:
                    input_text = f.read().strip()
        
        # Try to validate duration stretch factor
        if input_text:
            reference_duration = synthesize_reference_audio(input_text)
            if reference_duration is not None and reference_duration > 0:
                stretch_factor = duration / reference_duration
                
                # Expected stretch factor is ~1.25 (1/0.8), with tolerance 1.15-1.35
                if stretch_factor < 1.15:
                    comments.append(
                        f"Duration stretch factor {stretch_factor:.3f} is below minimum 1.15 "
                        f"(output: {duration:.2f}s, reference: {reference_duration:.2f}s). "
                        "This suggests the audio was not properly time-stretched to 0.8x speed."
                    )
                elif stretch_factor > 1.35:
                    comments.append(
                        f"Duration stretch factor {stretch_factor:.3f} exceeds maximum 1.35 "
                        f"(output: {duration:.2f}s, reference: {reference_duration:.2f}s)"
                    )
            else:
                # If we can't synthesize reference, do a heuristic check
                # For typical speech, expect at least 8-10 seconds for the medical imaging text
                # at 0.8x speed
                if duration < 8.0:
                    comments.append(
                        f"Duration {duration:.2f}s seems too short for time-stretched speech. "
                        "This may indicate incorrect speed manipulation (e.g., sample rate change "
                        "instead of true time-stretching)."
                    )
        else:
            # Fallback: basic duration sanity check
            if duration < 8.0:
                comments.append(
                    f"Duration {duration:.2f}s seems too short for the expected content at 0.8x speed"
                )
        
        # Determine overall result
        if not comments:
            result["Result"] = True
            result["comments"] = "All validations passed"
        else:
            result["Result"] = False
            result["comments"] = "; ".join(comments)
    
    except Exception as e:
        result["Process"] = False
        result["Result"] = False
        result["comments"] = f"Unexpected error: {str(e)}"
    
    # Write result
    with open(args.result, 'a') as f:
        f.write(json.dumps(result) + '\n')
    
    sys.exit(0)


if __name__ == '__main__':
    main()
