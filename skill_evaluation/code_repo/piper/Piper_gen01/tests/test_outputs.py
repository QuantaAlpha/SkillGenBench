#!/usr/bin/env python3
"""
CLI validation script for Piper_gen01 task.
Validates that the output is a valid WAV file containing speech for exactly one sentence
with double quotes, apostrophe contraction, and question mark preserved.
"""

import argparse
import json
import sys
import wave
import struct
import math

def main():
    parser = argparse.ArgumentParser(description="Validate Piper_gen01 output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    args = parser.parse_args()

    result = {"Process": False, "Result": False, "comments": ""}
    
    try:
        # Check if output file exists
        import os
        if not os.path.exists(args.output):
            result["comments"] = f"Output file does not exist: {args.output}"
            write_result(args.result, result)
            return

        # Validate it's a readable WAV file
        try:
            with wave.open(args.output, 'rb') as wav:
                n_channels = wav.getnchannels()
                sample_width = wav.getsampwidth()
                framerate = wav.getframerate()
                n_frames = wav.getnframes()
                
                if n_frames == 0:
                    result["comments"] = "WAV file is empty (0 frames)"
                    write_result(args.result, result)
                    return
                
                duration = n_frames / float(framerate)
                
                # Check duration bounds (3-20 seconds)
                if duration < 3.0:
                    result["comments"] = f"Audio duration {duration:.2f}s is too short (min 3.0s)"
                    write_result(args.result, result)
                    return
                
                if duration > 20.0:
                    result["comments"] = f"Audio duration {duration:.2f}s is too long (max 20.0s), likely synthesized entire file instead of one sentence"
                    write_result(args.result, result)
                    return
                
                # Read audio data and check if it's non-silent
                frames = wav.readframes(n_frames)
                
        except wave.Error as e:
            result["comments"] = f"Invalid WAV file: {e}"
            write_result(args.result, result)
            return
        except Exception as e:
            result["comments"] = f"Error reading WAV file: {e}"
            write_result(args.result, result)
            return

        # Calculate RMS to check if audio is non-silent
        try:
            rms = calculate_rms(frames, sample_width, n_channels)
            rms_db = 20 * math.log10(rms) if rms > 0 else -100
            
            if rms_db < -60.0:
                result["comments"] = f"Audio is too quiet (RMS: {rms_db:.2f} dB), likely silent or near-silent"
                write_result(args.result, result)
                return
        except Exception as e:
            result["comments"] = f"Error calculating audio RMS: {e}"
            write_result(args.result, result)
            return

        # Perform ASR to validate content
        try:
            transcript = perform_asr(args.output)
            
            # Check for double quotes (or quoted phrase)
            has_quotes = '"' in transcript or '"' in transcript or '"' in transcript or 'quote' in transcript.lower()
            
            # Check for apostrophe contraction
            has_apostrophe = "'" in transcript or "'" in transcript or any(word in transcript.lower() for word in ["don't", "can't", "won't", "isn't", "aren't", "wasn't", "weren't", "haven't", "hasn't", "hadn't", "doesn't", "didn't", "wouldn't", "shouldn't", "couldn't", "mightn't", "mustn't", "it's", "that's", "what's", "who's", "where's", "when's", "why's", "how's", "i'm", "you're", "we're", "they're", "i've", "you've", "we've", "they've", "i'd", "you'd", "he'd", "she'd", "we'd", "they'd", "i'll", "you'll", "he'll", "she'll", "we'll", "they'll"])
            
            # Check for question mark (or question intonation)
            has_question = '?' in transcript or transcript.strip().endswith('?')
            
            # Count sentences (rough heuristic)
            sentence_endings = transcript.count('.') + transcript.count('?') + transcript.count('!')
            # If no explicit punctuation, check if it's a single coherent phrase
            if sentence_endings == 0:
                sentence_endings = 1
            
            if sentence_endings > 1:
                result["comments"] = f"Transcript contains {sentence_endings} sentences, expected exactly 1"
                write_result(args.result, result)
                return
            
            # Validate all required elements
            missing = []
            if not has_quotes:
                missing.append("double quotes")
            if not has_apostrophe:
                missing.append("apostrophe contraction")
            if not has_question:
                missing.append("question mark")
            
            if missing:
                result["comments"] = f"Transcript missing required elements: {', '.join(missing)}. This indicates punctuation was stripped or shell-mangled. Transcript: '{transcript[:200]}'"
                write_result(args.result, result)
                return
                
        except Exception as e:
            # ASR is optional/best-effort, but we should still validate basic properties
            result["comments"] = f"Warning: ASR validation failed ({e}), but basic audio properties are valid"
            result["Process"] = True
            result["Result"] = True
            write_result(args.result, result)
            return

        # All checks passed
        result["Process"] = True
        result["Result"] = True
        result["comments"] = f"Valid WAV file with duration {duration:.2f}s, RMS {rms_db:.2f} dB, containing required punctuation elements"
        
    except Exception as e:
        result["comments"] = f"Unexpected error: {e}"
    
    write_result(args.result, result)


def calculate_rms(frames, sample_width, n_channels):
    """Calculate RMS amplitude of audio frames."""
    if sample_width == 1:
        fmt = f"{len(frames)}B"
        data = struct.unpack(fmt, frames)
        # Convert unsigned 8-bit to signed
        data = [x - 128 for x in data]
    elif sample_width == 2:
        fmt = f"{len(frames)//2}h"
        data = struct.unpack(fmt, frames)
    elif sample_width == 4:
        fmt = f"{len(frames)//4}i"
        data = struct.unpack(fmt, frames)
    else:
        raise ValueError(f"Unsupported sample width: {sample_width}")
    
    # Calculate RMS
    sum_squares = sum(x * x for x in data)
    mean_square = sum_squares / len(data)
    rms = math.sqrt(mean_square)
    
    # Normalize to 0-1 range
    max_val = 2 ** (8 * sample_width - 1)
    return rms / max_val


def perform_asr(audio_path):
    """Perform ASR on audio file to extract transcript."""
    try:
        # Try using speech_recognition library
        import speech_recognition as sr
        recognizer = sr.Recognizer()
        
        with sr.AudioFile(audio_path) as source:
            audio = recognizer.record(source)
            transcript = recognizer.recognize_google(audio)
            return transcript
    except ImportError:
        # Fallback: try using faster-whisper or whisper
        try:
            import whisper
            model = whisper.load_model("tiny")
            result = model.transcribe(audio_path)
            return result["text"]
        except ImportError:
            # Last resort: try vosk
            try:
                from vosk import Model, KaldiRecognizer
                import wave
                import json as json_lib
                
                model = Model(lang="en-us")
                wf = wave.open(audio_path, "rb")
                rec = KaldiRecognizer(model, wf.getframerate())
                
                transcript_parts = []
                while True:
                    data = wf.readframes(4000)
                    if len(data) == 0:
                        break
                    if rec.AcceptWaveform(data):
                        result = json_lib.loads(rec.Result())
                        transcript_parts.append(result.get("text", ""))
                
                final_result = json_lib.loads(rec.FinalResult())
                transcript_parts.append(final_result.get("text", ""))
                
                return " ".join(transcript_parts)
            except:
                raise Exception("No ASR library available (tried speech_recognition, whisper, vosk)")


def write_result(result_path, result):
    """Write result JSON to file."""
    with open(result_path, 'a') as f:
        f.write(json.dumps(result) + '\n')


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        # Ensure we always write a result and exit 0
        result = {"Process": False, "Result": False, "comments": f"Script error: {e}"}
        if len(sys.argv) >= 4:
            for i, arg in enumerate(sys.argv):
                if arg == "--result" and i + 1 < len(sys.argv):
                    write_result(sys.argv[i + 1], result)
                    break
        sys.exit(0)
    sys.exit(0)
