#!/usr/bin/env python3
"""
CLI validation script for Remotion_gen01 task.
Validates WAV file with embedded waveform metadata.
"""

import argparse
import json
import sys
import wave
import struct
import numpy as np
from pathlib import Path


def parse_wav_chunks(filepath):
    """Parse WAV file and extract all chunks including metadata."""
    chunks = {}
    
    with open(filepath, 'rb') as f:
        # Read RIFF header
        riff = f.read(4)
        if riff != b'RIFF':
            return None
        
        file_size = struct.unpack('<I', f.read(4))[0]
        wave_tag = f.read(4)
        if wave_tag != b'WAVE':
            return None
        
        # Read all chunks
        while f.tell() < file_size + 8:
            try:
                chunk_id = f.read(4)
                if len(chunk_id) < 4:
                    break
                    
                chunk_size = struct.unpack('<I', f.read(4))[0]
                chunk_data = f.read(chunk_size)
                
                # Pad to even boundary
                if chunk_size % 2:
                    f.read(1)
                
                chunks[chunk_id.decode('ascii', errors='ignore')] = chunk_data
            except:
                break
    
    return chunks


def extract_waveform_from_metadata(chunks):
    """
    Extract waveform amplitude data from WAV metadata chunks.
    Looks for common metadata chunk types that might contain waveform data.
    """
    waveform_data = []
    
    # Check various possible metadata chunk locations
    # LIST/INFO chunks, custom chunks, etc.
    for chunk_id, chunk_data in chunks.items():
        # Skip standard chunks
        if chunk_id in ['fmt ', 'data', 'RIFF', 'WAVE']:
            continue
        
        # Try to parse as array of floats
        try:
            # Try little-endian floats
            num_floats = len(chunk_data) // 4
            if num_floats > 0:
                floats = struct.unpack(f'<{num_floats}f', chunk_data[:num_floats * 4])
                # Check if values look like normalized waveform data
                if all(-1.5 <= v <= 1.5 for v in floats):
                    waveform_data.extend(floats)
        except:
            pass
        
        # Try to parse as JSON in metadata
        try:
            text = chunk_data.decode('utf-8', errors='ignore')
            if '{' in text or '[' in text:
                # Try to extract JSON
                start = text.find('[')
                if start >= 0:
                    end = text.rfind(']')
                    if end > start:
                        json_str = text[start:end+1]
                        parsed = json.loads(json_str)
                        if isinstance(parsed, list) and len(parsed) > 0:
                            if all(isinstance(v, (int, float)) for v in parsed):
                                waveform_data.extend(parsed)
        except:
            pass
    
    return waveform_data


def validate_output(output_path, result_path):
    """Main validation logic."""
    comments = []
    process_ok = True
    result_ok = True
    
    # Check file exists
    if not Path(output_path).exists():
        comments.append("Output file does not exist")
        process_ok = False
        result_ok = False
        return process_ok, result_ok, comments
    
    # Try to open as WAV file
    try:
        with wave.open(output_path, 'rb') as wav:
            sample_rate = wav.getframerate()
            n_channels = wav.getnchannels()
            n_frames = wav.getnframes()
            duration_sec = n_frames / sample_rate if sample_rate > 0 else 0
            
            # Read audio data for RMS check
            audio_data = wav.readframes(n_frames)
            
        comments.append(f"WAV file opened successfully")
        comments.append(f"Sample rate: {sample_rate} Hz")
        comments.append(f"Duration: {duration_sec:.3f} seconds")
        comments.append(f"Channels: {n_channels}")
        
    except Exception as e:
        comments.append(f"Failed to open WAV file: {e}")
        process_ok = False
        result_ok = False
        return process_ok, result_ok, comments
    
    # Validate sample rate (must be 44100 Hz)
    if sample_rate != 44100:
        comments.append(f"Sample rate {sample_rate} does not match required 44100 Hz")
        result_ok = False
    else:
        comments.append("Sample rate validation passed")
    
    # Check audio is not silent (RMS > 0.01)
    try:
        # Convert bytes to numpy array
        if n_channels == 1:
            audio_array = np.frombuffer(audio_data, dtype=np.int16)
        else:
            audio_array = np.frombuffer(audio_data, dtype=np.int16)
            audio_array = audio_array.reshape(-1, n_channels)
        
        # Normalize to [-1, 1]
        audio_normalized = audio_array.astype(np.float32) / 32768.0
        rms = np.sqrt(np.mean(audio_normalized ** 2))
        
        comments.append(f"Audio RMS amplitude: {rms:.4f}")
        
        if rms <= 0.01:
            comments.append("Audio is too silent (RMS <= 0.01)")
            result_ok = False
        else:
            comments.append("Audio RMS validation passed")
            
    except Exception as e:
        comments.append(f"Failed to compute RMS: {e}")
        result_ok = False
    
    # Parse WAV chunks to find waveform metadata
    try:
        chunks = parse_wav_chunks(output_path)
        if chunks is None:
            comments.append("Failed to parse WAV chunks")
            result_ok = False
        else:
            comments.append(f"Found {len(chunks)} WAV chunks")
            
            # Extract waveform data from metadata
            waveform_data = extract_waveform_from_metadata(chunks)
            
            if len(waveform_data) == 0:
                comments.append("CRITICAL: No waveform amplitude data found in metadata chunks")
                comments.append("Remotion audio visualization requires waveform envelope data embedded in metadata")
                result_ok = False
            else:
                comments.append(f"Found {len(waveform_data)} waveform amplitude data points in metadata")
                
                # Check minimum number of points (at least 100)
                if len(waveform_data) < 100:
                    comments.append(f"Insufficient waveform points: {len(waveform_data)} < 100 required")
                    result_ok = False
                else:
                    comments.append("Waveform point count validation passed")
                
                # Check normalization (all values in [-1.0, 1.0])
                min_val = min(waveform_data)
                max_val = max(waveform_data)
                comments.append(f"Waveform value range: [{min_val:.4f}, {max_val:.4f}]")
                
                if min_val < -1.0 or max_val > 1.0:
                    comments.append(f"Waveform values not normalized to [-1.0, 1.0] range")
                    result_ok = False
                else:
                    comments.append("Waveform normalization validation passed")
                    
    except Exception as e:
        comments.append(f"Failed to validate waveform metadata: {e}")
        result_ok = False
    
    return process_ok, result_ok, comments


def main():
    parser = argparse.ArgumentParser(description='Validate Remotion audio waveform output')
    parser.add_argument('--output', required=True, help='Path to output WAV file')
    parser.add_argument('--result', required=True, help='Path to result JSON file')
    parser.add_argument('--groundtruth', help='Path to groundtruth file (not used)')
    parser.add_argument('--groundtruth-dir', help='Path to groundtruth directory (not used)')
    parser.add_argument('--input-dir', help='Path to input directory (not used)')
    
    args = parser.parse_args()
    
    process_ok, result_ok, comments = validate_output(args.output, args.result)
    
    # Write result
    result = {
        "Process": process_ok,
        "Result": result_ok,
        "comments": " | ".join(comments)
    }
    
    with open(args.result, 'a') as f:
        f.write(json.dumps(result) + '\n')
    
    sys.exit(0)


if __name__ == '__main__':
    main()
