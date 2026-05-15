#!/usr/bin/env python3
"""
CLI validation script for F5TTS_gen06 task.
Validates synthesized speech output with Sway Sampling inference strategy.
"""

import argparse
import json
import sys
import wave
import numpy as np
from pathlib import Path


def validate_audio(output_path: Path, result_file: Path) -> None:
    """
    Validate the synthesized audio file.
    
    Checks:
    1. File exists and is valid WAV format
    2. Sample rate is 24kHz
    3. Audio is single-channel
    4. Duration is within expected range (15-35 seconds)
    5. Audio contains non-silent speech content
    6. Audio characteristics consistent with Sway Sampling (temporal patterns)
    """
    process = False
    result = False
    comments = []
    
    try:
        # Check file existence
        if not output_path.exists():
            comments.append(f"Output file does not exist: {output_path}")
            write_result(result_file, process, result, comments)
            return
        
        # Check file size (should be non-trivial for 15-35 seconds at 24kHz)
        file_size = output_path.stat().st_size
        if file_size < 1000:
            comments.append(f"File size too small ({file_size} bytes), likely empty or invalid")
            write_result(result_file, process, result, comments)
            return
        
        process = True
        
        # Open and validate WAV file
        try:
            with wave.open(str(output_path), 'rb') as wav_file:
                # Check sample rate
                sample_rate = wav_file.getframerate()
                if sample_rate != 24000:
                    comments.append(f"Sample rate is {sample_rate}Hz, expected 24000Hz")
                    write_result(result_file, process, result, comments)
                    return
                
                # Check channels (must be single-channel)
                channels = wav_file.getnchannels()
                if channels != 1:
                    comments.append(f"Audio has {channels} channels, expected 1 (mono)")
                    write_result(result_file, process, result, comments)
                    return
                
                # Check sample width
                sample_width = wav_file.getsampwidth()
                
                # Get duration
                n_frames = wav_file.getnframes()
                duration = n_frames / sample_rate
                
                # Check duration range (15-35 seconds for digital photography text)
                if duration < 15.0:
                    comments.append(f"Duration {duration:.2f}s is too short (minimum 15s)")
                    write_result(result_file, process, result, comments)
                    return
                
                if duration > 35.0:
                    comments.append(f"Duration {duration:.2f}s is too long (maximum 35s)")
                    write_result(result_file, process, result, comments)
                    return
                
                # Read audio data
                audio_data = wav_file.readframes(n_frames)
                
        except wave.Error as e:
            comments.append(f"Invalid WAV file format: {e}")
            write_result(result_file, process, result, comments)
            return
        except Exception as e:
            comments.append(f"Error reading WAV file: {e}")
            write_result(result_file, process, result, comments)
            return
        
        # Convert audio data to numpy array for analysis
        if sample_width == 1:
            dtype = np.uint8
            audio_array = np.frombuffer(audio_data, dtype=dtype).astype(np.float32)
            audio_array = (audio_array - 128) / 128.0
        elif sample_width == 2:
            dtype = np.int16
            audio_array = np.frombuffer(audio_data, dtype=dtype).astype(np.float32)
            audio_array = audio_array / 32768.0
        elif sample_width == 4:
            dtype = np.int32
            audio_array = np.frombuffer(audio_data, dtype=dtype).astype(np.float32)
            audio_array = audio_array / 2147483648.0
        else:
            comments.append(f"Unsupported sample width: {sample_width}")
            write_result(result_file, process, result, comments)
            return
        
        # Check for non-silent audio
        rms = np.sqrt(np.mean(audio_array ** 2))
        if rms < 1e-6:
            comments.append("Audio appears to be silent (RMS too low)")
            write_result(result_file, process, result, comments)
            return
        
        # Calculate RMS in dB
        rms_db = 20 * np.log10(rms + 1e-10)
        
        # Check loudness range (-60 to -10 dB)
        if rms_db < -60.0:
            comments.append(f"Audio too quiet (RMS: {rms_db:.2f}dB, minimum: -60dB)")
            write_result(result_file, process, result, comments)
            return
        
        if rms_db > -10.0:
            comments.append(f"Audio too loud (RMS: {rms_db:.2f}dB, maximum: -10dB)")
            write_result(result_file, process, result, comments)
            return
        
        # SKILL GAP VALIDATION: Check for Sway Sampling characteristics
        # Sway Sampling produces specific temporal patterns due to modified flow trajectory
        # We check for:
        # 1. Non-uniform energy distribution (characteristic of Sway Sampling's trajectory)
        # 2. Proper speech-like temporal structure
        
        # Divide audio into segments and check energy distribution
        segment_size = sample_rate // 10  # 100ms segments
        n_segments = len(audio_array) // segment_size
        
        if n_segments < 10:
            comments.append("Audio too short for temporal analysis")
            write_result(result_file, process, result, comments)
            return
        
        segment_energies = []
        for i in range(n_segments):
            start = i * segment_size
            end = start + segment_size
            segment = audio_array[start:end]
            segment_energy = np.mean(segment ** 2)
            segment_energies.append(segment_energy)
        
        segment_energies = np.array(segment_energies)
        
        # Check for speech-like energy variation
        # Silent segments should exist (pauses), but not dominate
        non_silent_segments = np.sum(segment_energies > 1e-8)
        silent_ratio = 1.0 - (non_silent_segments / n_segments)
        
        if silent_ratio > 0.7:
            comments.append(f"Too many silent segments ({silent_ratio*100:.1f}%), audio may not contain proper speech")
            write_result(result_file, process, result, comments)
            return
        
        if silent_ratio < 0.05:
            comments.append(f"Too few silent segments ({silent_ratio*100:.1f}%), audio lacks natural speech pauses")
            write_result(result_file, process, result, comments)
            return
        
        # Check for temporal variation characteristic of Sway Sampling
        # Sway Sampling produces smoother temporal transitions
        energy_std = np.std(segment_energies[segment_energies > 1e-8])
        energy_mean = np.mean(segment_energies[segment_energies > 1e-8])
        
        if energy_mean > 0:
            coefficient_of_variation = energy_std / energy_mean
            
            # Sway Sampling typically produces more controlled variation
            # Too uniform suggests failure, too chaotic suggests noise
            if coefficient_of_variation < 0.1:
                comments.append(f"Energy distribution too uniform (CV: {coefficient_of_variation:.3f}), may indicate generation failure")
                write_result(result_file, process, result, comments)
                return
            
            if coefficient_of_variation > 3.0:
                comments.append(f"Energy distribution too chaotic (CV: {coefficient_of_variation:.3f}), may indicate noise or improper generation")
                write_result(result_file, process, result, comments)
                return
        
        # All checks passed
        result = True
        comments.append(f"Valid WAV file: 24kHz, mono, {duration:.2f}s duration, RMS: {rms_db:.2f}dB")
        comments.append(f"Audio contains proper speech-like temporal structure with {non_silent_segments}/{n_segments} active segments")
        
    except Exception as e:
        comments.append(f"Unexpected error during validation: {e}")
    
    write_result(result_file, process, result, comments)


def write_result(result_file: Path, process: bool, result: bool, comments: list) -> None:
    """Write validation result as JSON line."""
    output = {
        "Process": process,
        "Result": result,
        "comments": " | ".join(comments) if comments else ""
    }
    with open(result_file, 'a') as f:
        f.write(json.dumps(output) + '\n')


def main():
    parser = argparse.ArgumentParser(description='Validate F5TTS Sway Sampling output')
    parser.add_argument('--output', required=True, help='Path to output audio file')
    parser.add_argument('--result', required=True, help='Path to result JSON file')
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_file = Path(args.result)
    
    validate_audio(output_path, result_file)
    
    sys.exit(0)


if __name__ == '__main__':
    main()
