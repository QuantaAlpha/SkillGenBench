#!/usr/bin/env python3
"""Fallback validation script for NeuroKit_gtb02."""

import argparse
import csv
import json
import math
import sqlite3
from pathlib import Path

TASK_ID = "NeuroKit_gtb02"
OUTPUT_KIND = "csv"
REFERENCE_MODE = "single_file"
REFERENCE_STRATEGY = "existing_groundtruth"
REFERENCE_TYPE = "exact"


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def compare_text(left: str, right: str) -> bool:
    return " ".join(left.split()) == " ".join(right.split())


def compare_image_exact(left_path: Path, right_path: Path) -> tuple[bool, str]:
    try:
        from PIL import Image, ImageChops
    except Exception as exc:
        return False, f"Pillow unavailable for exact image comparison: {exc}"

    try:
        with Image.open(left_path) as left_img, Image.open(right_path) as right_img:
            if left_img.size != right_img.size:
                return False, f"Image size mismatch: {left_img.size} vs {right_img.size}"
            if left_img.mode != right_img.mode:
                return False, f"Image mode mismatch: {left_img.mode} vs {right_img.mode}"
            diff = ImageChops.difference(left_img, right_img)
            if diff.getbbox() is not None:
                return False, "Image pixels do not exactly match the reference image"
    except Exception as exc:
        return False, f"Failed to compare images: {exc}"
    return True, ""


def compare_image_reference(left_path: Path, right_path: Path) -> tuple[bool, str]:
    try:
        import numpy as np
        from PIL import Image
    except Exception as exc:
        return False, f"Image similarity comparison unavailable: {exc}"

    try:
        with Image.open(left_path) as left_img, Image.open(right_path) as right_img:
            if left_img.size != right_img.size:
                return False, f"Image size mismatch: {left_img.size} vs {right_img.size}"

            left_rgba = left_img.convert("RGBA")
            right_rgba = right_img.convert("RGBA")
            left = np.asarray(left_rgba, dtype=np.float32)
            right = np.asarray(right_rgba, dtype=np.float32)
    except Exception as exc:
        return False, f"Failed to compare images: {exc}"

    mae = float(np.mean(np.abs(left - right)))
    alpha_left = left[..., 3] > 24
    alpha_right = right[..., 3] > 24
    intersection = float(np.logical_and(alpha_left, alpha_right).sum())
    union = float(np.logical_or(alpha_left, alpha_right).sum())
    mask_iou = 1.0 if union == 0 else intersection / union

    if mask_iou < 0.68:
        return False, f"Foreground mask differs too much from reference (IoU={mask_iou:.3f})"
    if mae > 28.0:
        return False, f"Image mean absolute error is too high (MAE={mae:.2f})"
    return True, ""


def compare_pdf_exact(left_path: Path, right_path: Path) -> tuple[bool, str]:
    try:
        from pypdf import PdfReader
    except Exception as exc:
        return False, f"pypdf unavailable for exact PDF comparison: {exc}"

    def _metadata_payload(reader):
        meta = reader.metadata or {}
        return {str(key): "" if value is None else str(value) for key, value in meta.items()}

    def _page_rotation(page) -> int:
        try:
            value = page.get("/Rotate", 0)
            return int(value or 0)
        except Exception:
            return 0

    def _page_box(page, name: str):
        box = getattr(page, name, None)
        if box is None:
            return None
        try:
            return [float(item) for item in box]
        except Exception:
            return str(box)

    try:
        left_reader = PdfReader(str(left_path))
        right_reader = PdfReader(str(right_path))
    except Exception as exc:
        return False, f"Failed to open PDF: {exc}"

    if len(left_reader.pages) != len(right_reader.pages):
        return False, f"PDF page count mismatch: {len(left_reader.pages)} vs {len(right_reader.pages)}"
    if _metadata_payload(left_reader) != _metadata_payload(right_reader):
        return False, "PDF metadata does not exactly match the reference"

    for idx, (left_page, right_page) in enumerate(zip(left_reader.pages, right_reader.pages), start=1):
        if _page_rotation(left_page) != _page_rotation(right_page):
            return False, f"PDF page rotation mismatch on page {idx}"
        if _page_box(left_page, "mediabox") != _page_box(right_page, "mediabox"):
            return False, f"PDF MediaBox mismatch on page {idx}"
        if _page_box(left_page, "cropbox") != _page_box(right_page, "cropbox"):
            return False, f"PDF CropBox mismatch on page {idx}"
        left_text = (left_page.extract_text() or "").strip()
        right_text = (right_page.extract_text() or "").strip()
        if not compare_text(left_text, right_text):
            return False, f"PDF page text mismatch on page {idx}"
    return True, ""


def compare_video_reference(left_path: Path, right_path: Path) -> tuple[bool, str]:
    try:
        import numpy as np
        from moviepy import VideoFileClip
    except Exception as exc:
        return False, f"MoviePy unavailable for video comparison: {exc}"

    left_clip = None
    right_clip = None
    try:
        left_clip = VideoFileClip(str(left_path))
        right_clip = VideoFileClip(str(right_path))

        if list(left_clip.size) != list(right_clip.size):
            return False, f"Video size mismatch: {left_clip.size} vs {right_clip.size}"

        if abs(float(left_clip.duration or 0.0) - float(right_clip.duration or 0.0)) > 0.20:
            return False, f"Video duration mismatch: {left_clip.duration} vs {right_clip.duration}"

        if bool(left_clip.audio is not None) != bool(right_clip.audio is not None):
            return False, "Video audio-track presence differs from the reference"

        duration = max(0.25, min(float(left_clip.duration or 0.0), float(right_clip.duration or 0.0)))
        times = [duration * frac for frac in (0.15, 0.35, 0.55, 0.75, 0.90)]
        for sample_time in times:
            t_left = min(sample_time, max(0.0, float(left_clip.duration or 0.0) - 0.05))
            t_right = min(sample_time, max(0.0, float(right_clip.duration or 0.0) - 0.05))
            left_frame = left_clip.get_frame(t_left).astype(np.float32)
            right_frame = right_clip.get_frame(t_right).astype(np.float32)
            if left_frame.shape != right_frame.shape:
                return False, f"Video frame shape mismatch at t={sample_time:.2f}s"
            mae = float(np.mean(np.abs(left_frame - right_frame)))
            if mae > 18.0:
                return False, f"Video frame differs too much from reference at t={sample_time:.2f}s (MAE={mae:.2f})"
    except Exception as exc:
        return False, f"Failed to compare videos: {exc}"
    finally:
        try:
            if left_clip is not None:
                left_clip.close()
        except Exception:
            pass
        try:
            if right_clip is not None:
                right_clip.close()
        except Exception:
            pass
    return True, ""


def compare_audio_reference(left_path: Path, right_path: Path) -> tuple[bool, str]:
    try:
        import numpy as np
        import soundfile as sf
    except Exception as exc:
        return False, f"Audio comparison unavailable: {exc}"

    try:
        left_audio, left_sr = sf.read(str(left_path), always_2d=True)
        right_audio, right_sr = sf.read(str(right_path), always_2d=True)
    except Exception as exc:
        return False, f"Failed to inspect audio: {exc}"

    if int(left_sr) != int(right_sr):
        return False, f"Sample rate mismatch: {left_sr} vs {right_sr}"
    if left_audio.shape != right_audio.shape:
        return False, f"Audio shape mismatch: {left_audio.shape} vs {right_audio.shape}"

    mae = float(np.mean(np.abs(left_audio.astype(np.float32) - right_audio.astype(np.float32))))
    if mae > 0.0015:
        return False, f"Audio waveform differs too much from reference (MAE={mae:.6f})"
    return True, ""


def compare_audio_spectral_reference(left_path: Path, right_path: Path) -> tuple[bool, str]:
    try:
        import numpy as np
        import soundfile as sf
        from scipy.signal import stft
    except Exception as exc:
        return False, f"Spectral audio comparison unavailable: {exc}"

    try:
        left_audio, left_sr = sf.read(str(left_path), always_2d=False)
        right_audio, right_sr = sf.read(str(right_path), always_2d=False)
    except Exception as exc:
        return False, f"Failed to inspect audio: {exc}"

    if int(left_sr) != int(right_sr):
        return False, f"Sample rate mismatch: {left_sr} vs {right_sr}"

    left = np.asarray(left_audio, dtype=np.float32).reshape(-1)
    right = np.asarray(right_audio, dtype=np.float32).reshape(-1)
    if left.size == 0 or right.size == 0:
        return False, "Audio output is empty"

    if abs(left.size - right.size) > max(int(0.05 * right_sr), right.size // 10):
        return False, f"Audio length differs too much from reference: {left.size} vs {right.size} samples"

    left = left / max(1e-8, float(np.max(np.abs(left))))
    right = right / max(1e-8, float(np.max(np.abs(right))))

    nperseg = min(1024, max(128, 2 ** int(np.floor(np.log2(min(left.size, right.size, 1024))))))
    noverlap = max(0, nperseg // 2)
    _, _, left_spec = stft(left, fs=left_sr, nperseg=nperseg, noverlap=noverlap, boundary=None)
    _, _, right_spec = stft(right, fs=right_sr, nperseg=nperseg, noverlap=noverlap, boundary=None)

    left_mag = np.abs(left_spec)
    right_mag = np.abs(right_spec)
    freq_bins = min(left_mag.shape[0], right_mag.shape[0])
    time_bins = min(left_mag.shape[1], right_mag.shape[1])
    if freq_bins == 0 or time_bins == 0:
        return False, "Unable to compute spectral features for comparison"

    left_vec = left_mag[:freq_bins, :time_bins].astype(np.float64).reshape(-1)
    right_vec = right_mag[:freq_bins, :time_bins].astype(np.float64).reshape(-1)
    left_norm = float(np.linalg.norm(left_vec))
    right_norm = float(np.linalg.norm(right_vec))
    if left_norm <= 1e-12 or right_norm <= 1e-12:
        return False, "Audio spectrum is near-silent"

    cosine = float(np.dot(left_vec, right_vec) / (left_norm * right_norm))
    if cosine < 0.72:
        return False, f"Audio spectrum differs too much from reference (cosine={cosine:.3f})"
    return True, ""


def compare_sqlite_exact(left_path: Path, right_path: Path) -> tuple[bool, str]:
    def _read_db(path: Path):
        conn = sqlite3.connect(str(path))
        try:
            tables = [
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
                ).fetchall()
            ]
            payload = {}
            for table in tables:
                schema = conn.execute(f'PRAGMA table_info("{table}")').fetchall()
                rows = conn.execute(f'SELECT * FROM "{table}" ORDER BY rowid').fetchall()
                payload[table] = {"schema": schema, "rows": rows}
            return payload
        finally:
            conn.close()

    try:
        left_payload = _read_db(left_path)
        right_payload = _read_db(right_path)
    except Exception as exc:
        return False, f"Failed to inspect SQLite database: {exc}"
    if left_payload != right_payload:
        return False, "SQLite schema or row content does not exactly match the reference database"
    return True, ""


def compare_json_values(left, right) -> bool:
    if isinstance(right, bool):
        return isinstance(left, bool) and left is right
    if right is None:
        return left is None
    if isinstance(right, (int, float)) and not isinstance(right, bool):
        if not isinstance(left, (int, float)) or isinstance(left, bool):
            return False
        if isinstance(left, float) or isinstance(right, float):
            return math.isclose(float(left), float(right), rel_tol=1e-5, abs_tol=1e-8)
        return int(left) == int(right)
    if isinstance(right, str):
        return isinstance(left, str) and left == right
    if isinstance(right, list):
        return isinstance(left, list) and len(left) == len(right) and all(
            compare_json_values(left_item, right_item)
            for left_item, right_item in zip(left, right)
        )
    if isinstance(right, dict):
        return isinstance(left, dict) and set(left.keys()) == set(right.keys()) and all(
            compare_json_values(left[key], right[key])
            for key in sorted(right.keys())
        )
    return left == right


def load_oracle_json(path: Path) -> dict:
    try:
        payload = json.loads(load_text(path))
    except Exception as exc:
        raise RuntimeError(f"Invalid oracle JSON: {exc}")
    if not isinstance(payload, dict):
        raise RuntimeError("Oracle JSON must be an object")
    return payload


def _validate_text_oracle(output_path: Path, checks: dict) -> tuple[bool, str]:
    text = load_text(output_path)
    for expected in checks.get("required_substrings") or []:
        if expected not in text:
            return False, f"Missing required substring: {expected}"
    for forbidden in checks.get("forbidden_substrings") or []:
        if forbidden in text:
            return False, f"Contains forbidden substring: {forbidden}"
    return True, ""


def _validate_json_oracle(output_path: Path, checks: dict) -> tuple[bool, str]:
    try:
        payload = json.loads(load_text(output_path))
    except Exception as exc:
        return False, f"Invalid JSON: {exc}"
    exact_keys = checks.get("exact_keys") or []
    if exact_keys and (not isinstance(payload, dict) or set(payload.keys()) != set(exact_keys)):
        return False, f"JSON keys mismatch: expected {sorted(exact_keys)}"
    required_keys = checks.get("required_keys") or []
    if required_keys and (not isinstance(payload, dict) or not set(required_keys).issubset(set(payload.keys()))):
        return False, f"JSON missing required keys: {sorted(required_keys)}"
    return True, ""


def _validate_csv_oracle(output_path: Path, checks: dict) -> tuple[bool, str]:
    try:
        with output_path.open("r", encoding="utf-8", errors="ignore", newline="") as fh:
            rows = list(csv.reader(fh))
    except Exception as exc:
        return False, f"Invalid CSV: {exc}"
    if not rows:
        return False, "CSV output is empty"
    exact_columns = checks.get("exact_columns") or []
    if exact_columns and rows[0] != exact_columns:
        return False, f"CSV header mismatch: expected {exact_columns} got {rows[0]}"
    return True, ""


def _validate_image_oracle(output_path: Path, checks: dict) -> tuple[bool, str]:
    try:
        from PIL import Image
    except Exception:
        Image = None

    ext = str(checks.get("file_extension") or "").strip().lower()
    if ext and output_path.suffix.lower() != ext:
        return False, f"Unexpected image extension: {output_path.suffix}"
    if Image is None:
        if output_path.stat().st_size <= 0:
            return False, "Image output is empty"
        return True, ""
    try:
        with Image.open(output_path) as img:
            dimensions = checks.get("dimensions")
            if isinstance(dimensions, list) and len(dimensions) == 2:
                if [int(img.width), int(img.height)] != [int(dimensions[0]), int(dimensions[1])]:
                    return False, f"Image dimensions mismatch: expected {dimensions} got {[img.width, img.height]}"
            mode = str(checks.get("mode") or "").strip()
            if mode and img.mode != mode:
                return False, f"Image mode mismatch: expected {mode} got {img.mode}"
    except Exception as exc:
        return False, f"Failed to open image: {exc}"
    return True, ""


def _validate_audio_oracle(output_path: Path, checks: dict) -> tuple[bool, str]:
    ext = str(checks.get("file_extension") or "").strip().lower()
    if ext and output_path.suffix.lower() != ext:
        return False, f"Unexpected audio extension: {output_path.suffix}"
    if output_path.stat().st_size <= 0:
        return False, "Audio output is empty"
    if output_path.suffix.lower() == ".wav":
        try:
            import wave
            with wave.open(str(output_path), "rb") as wav:
                sample_rate = checks.get("sample_rate")
                if sample_rate and int(wav.getframerate()) != int(sample_rate):
                    return False, f"Sample rate mismatch: expected {sample_rate} got {wav.getframerate()}"
                duration_range = checks.get("duration_range_seconds")
                if isinstance(duration_range, list) and len(duration_range) == 2 and wav.getframerate() > 0:
                    duration = wav.getnframes() / float(wav.getframerate())
                    if not (float(duration_range[0]) <= duration <= float(duration_range[1])):
                        return False, f"Duration out of range: {duration}"
        except Exception as exc:
            return False, f"Failed to inspect WAV output: {exc}"
    return True, ""


def _validate_video_oracle(output_path: Path, checks: dict) -> tuple[bool, str]:
    ext = str(checks.get("file_extension") or "").strip().lower()
    if ext and output_path.suffix.lower() != ext:
        return False, f"Unexpected video extension: {output_path.suffix}"
    if output_path.stat().st_size <= 0:
        return False, "Video output is empty"
    return True, ""


def _validate_directory_oracle(output_path: Path, checks: dict) -> tuple[bool, str]:
    if not output_path.is_dir():
        return False, f"Expected directory output, got {output_path}"
    required_files = checks.get("required_files") or []
    missing = [name for name in required_files if not (output_path / name).exists()]
    if missing:
        return False, f"Directory output missing required files: {missing}"
    return True, ""


def validate_oracle_reference(output_path: Path, oracle_path: Path) -> tuple[bool, str]:
    oracle = load_oracle_json(oracle_path)
    oracle_kind = str(oracle.get("output_kind") or OUTPUT_KIND).strip().lower() or OUTPUT_KIND
    checks = oracle.get("checks") or {}
    if not isinstance(checks, dict):
        checks = {}
    if oracle_kind == "json":
        return _validate_json_oracle(output_path, checks)
    if oracle_kind == "csv":
        return _validate_csv_oracle(output_path, checks)
    if oracle_kind == "text":
        return _validate_text_oracle(output_path, checks)
    if oracle_kind == "image":
        return _validate_image_oracle(output_path, checks)
    if oracle_kind == "audio":
        return _validate_audio_oracle(output_path, checks)
    if oracle_kind == "video":
        return _validate_video_oracle(output_path, checks)
    if oracle_kind == "directory":
        return _validate_directory_oracle(output_path, checks)
    return True, ""


def validate(output_path: Path, groundtruth: str | None = None, groundtruth_dir: str | None = None) -> dict:
    result = {"Process": False, "Result": False, "comments": ""}
    if not output_path.exists():
        result["comments"] = f"Output file not found: {output_path}"
        return result
    result["Process"] = True

    if OUTPUT_KIND == "json":
        try:
            payload = json.loads(load_text(output_path))
            if not isinstance(payload, (dict, list)):
                result["comments"] = "JSON output parsed but is not a dict/list"
                return result
        except Exception as exc:
            result["comments"] = f"Invalid JSON: {exc}"
            return result
    elif OUTPUT_KIND == "csv":
        try:
            with output_path.open("r", encoding="utf-8", errors="ignore", newline="") as fh:
                rows = list(csv.reader(fh))
            if not rows:
                result["comments"] = "CSV output is empty"
                return result
        except Exception as exc:
            result["comments"] = f"Invalid CSV: {exc}"
            return result
    elif output_path.is_file() and output_path.stat().st_size == 0:
        result["comments"] = "Output file is empty"
        return result

    if REFERENCE_MODE == "single_file" and groundtruth:
        gt_path = Path(groundtruth)
        if not gt_path.exists():
            result["comments"] = f"Reference file not found: {gt_path}"
            return result
        if REFERENCE_STRATEGY in {"llm_oracle_reference", "generic_oracle_reference"} or REFERENCE_TYPE == "oracle":
            ok, comments = validate_oracle_reference(output_path, gt_path)
            if not ok:
                result["comments"] = comments
                return result
        if REFERENCE_STRATEGY == "payload_text" and OUTPUT_KIND == "image":
            expected = load_text(gt_path).strip()
            decoded = ""
            decode_errors: list[str] = []
            try:
                from stegano import lsb
                decoded = (lsb.reveal(str(output_path)) or "").strip()
            except Exception as exc:
                decode_errors.append(f"stegano decode failed: {exc}")
            if not decoded:
                try:
                    import cv2
                    try:
                        from imwatermark import WatermarkDecoder
                    except Exception:
                        WatermarkDecoder = None
                    image = cv2.imread(str(output_path))
                    if image is None:
                        raise RuntimeError("Failed to read image for watermark decode")
                    if WatermarkDecoder is None:
                        raise RuntimeError("WatermarkDecoder is unavailable")
                    decoder = WatermarkDecoder("bytes", 256)
                    payload = decoder.decode(image, "dwtDct")
                    decoded = payload.decode("utf-8", errors="ignore").strip("\x00").strip()
                except Exception as exc:
                    decode_errors.append(f"invisible watermark decode failed: {exc}")
            if not decoded:
                result["comments"] = "Unable to decode payload from output image. " + "; ".join(decode_errors)
                return result
            if expected not in decoded:
                result["comments"] = f"Decoded payload mismatch: expected '{expected}' got '{decoded}'"
                return result
        elif OUTPUT_KIND == "json":
            try:
                output_json = json.loads(load_text(output_path))
                reference_json = json.loads(load_text(gt_path))
            except Exception as exc:
                result["comments"] = f"Failed to parse JSON reference comparison: {exc}"
                return result
            if not compare_json_values(output_json, reference_json):
                result["comments"] = "Output JSON does not semantically match the reference JSON"
                return result
        elif OUTPUT_KIND == "csv":
            try:
                with output_path.open("r", encoding="utf-8", errors="ignore", newline="") as out_fh:
                    output_rows = list(csv.reader(out_fh))
                with gt_path.open("r", encoding="utf-8", errors="ignore", newline="") as gt_fh:
                    reference_rows = list(csv.reader(gt_fh))
            except Exception as exc:
                result["comments"] = f"Failed to parse CSV reference comparison: {exc}"
                return result
            if output_rows != reference_rows:
                result["comments"] = "Output CSV does not exactly match the reference table"
                return result
        elif OUTPUT_KIND == "text":
            if not compare_text(load_text(output_path), load_text(gt_path)):
                result["comments"] = "Output text does not match reference text after normalization"
                return result
        elif OUTPUT_KIND == "image":
            if REFERENCE_TYPE == "image" or REFERENCE_STRATEGY in ('repo_specific_background_reference', 'repo_specific_superresolution_reference'):
                ok, comments = compare_image_reference(output_path, gt_path)
            else:
                ok, comments = compare_image_exact(output_path, gt_path)
            if not ok:
                result["comments"] = comments
                return result
        elif OUTPUT_KIND == "audio":
            if REFERENCE_STRATEGY == "repo_specific_librosa_cqt_reference":
                ok, comments = compare_audio_spectral_reference(output_path, gt_path)
            else:
                ok, comments = compare_audio_reference(output_path, gt_path)
            if not ok:
                result["comments"] = comments
                return result
        elif OUTPUT_KIND == "pdf":
            ok, comments = compare_pdf_exact(output_path, gt_path)
            if not ok:
                result["comments"] = comments
                return result
        elif OUTPUT_KIND == "video":
            ok, comments = compare_video_reference(output_path, gt_path)
            if not ok:
                result["comments"] = comments
                return result
        elif OUTPUT_KIND == "binary" and output_path.suffix.lower() in {".db", ".sqlite"} and gt_path.suffix.lower() in {".db", ".sqlite"}:
            ok, comments = compare_sqlite_exact(output_path, gt_path)
            if not ok:
                result["comments"] = comments
                return result
    elif REFERENCE_MODE in {"directory", "multi_reference"} and groundtruth_dir:
        gt_dir = Path(groundtruth_dir)
        if not gt_dir.exists():
            result["comments"] = f"Reference directory not found: {gt_dir}"
            return result
        if output_path.is_dir():
            gt_names = sorted(p.name for p in gt_dir.iterdir())
            out_names = sorted(p.name for p in output_path.iterdir())
            if gt_names and gt_names != out_names:
                result["comments"] = f"Output directory contents do not match reference set: {out_names} vs {gt_names}"
                return result

    result["Result"] = True
    result["comments"] = "Fallback validation passed"
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--result", required=True)
    parser.add_argument("--groundtruth")
    parser.add_argument("--groundtruth-dir")
    parser.add_argument("--input-dir")
    args = parser.parse_args()
    outcome = validate(Path(args.output), groundtruth=args.groundtruth, groundtruth_dir=args.groundtruth_dir)
    Path(args.result).parent.mkdir(parents=True, exist_ok=True)
    with open(args.result, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(outcome, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
