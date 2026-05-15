#!/usr/bin/env python3
"""Build a deterministic restoration pipeline plan from precomputed
image metadata, following Bringing-Old-Photos-Back-to-Life conventions.

Takes JSON input describing image properties and processing options,
produces a deterministic pipeline configuration without requiring
actual image files or OpenCV.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


def _pad_to_multiple(value: int, multiple: int = 16) -> int:
    """Round up to nearest multiple."""
    return int(math.ceil(value / multiple) * multiple)


def build_pipeline_plan(input_path: Path) -> dict:
    payload = json.loads(input_path.read_text(encoding="utf-8"))

    image_name = payload["image_name"]
    original_h = int(payload["original_height"])
    original_w = int(payload["original_width"])
    with_scratch = bool(payload["with_scratch"])
    hr_mode = bool(payload["hr_mode"])
    face_enhance = bool(payload["face_enhance"])
    num_faces = int(payload["num_faces"])

    # Global restoration input dimensions: resize longest side to 256
    if original_h >= original_w:
        global_h = 256
        global_w = int(round(original_w * 256 / original_h))
    else:
        global_w = 256
        global_h = int(round(original_h * 256 / original_w))

    padded_h = _pad_to_multiple(global_h, 16)
    padded_w = _pad_to_multiple(global_w, 16)

    # Face enhancement: enabled only when faces are present
    face_enhance_enabled = face_enhance and num_faces > 0

    # HR mode configuration
    hr_config = None
    if hr_mode:
        hr_config = {
            "enabled": True,
            "patch_size": 256,
            "overlap": 64,
            "num_patches_h": int(math.ceil((original_h - 64) / (256 - 64))) if original_h > 256 else 1,
            "num_patches_w": int(math.ceil((original_w - 64) / (256 - 64))) if original_w > 256 else 1,
        }

    # Pipeline stages
    stages = []
    if with_scratch:
        stages.extend(["scratch_detection", "scratch_inpainting"])
    stages.append("global_restoration")
    if face_enhance_enabled:
        stages.extend(["face_detection", "face_enhancement", "face_blending"])
    if hr_mode:
        stages.append("hr_patch_processing")

    return {
        "schema": "descratch_pipeline_plan_v1",
        "source_file": input_path.name,
        "image_name": image_name,
        "original_height": original_h,
        "original_width": original_w,
        "global_input_height": global_h,
        "global_input_width": global_w,
        "padded_height": padded_h,
        "padded_width": padded_w,
        "padding_multiple": 16,
        "resized_longest_side": 256,
        "pipeline_stages": stages,
        "scratch_detection": {
            "enabled": with_scratch,
            "binarize_threshold": 0.5,
            "morph_cleanup_sequence": "close_then_open",
            "morph_close_kernel": 3,
            "morph_open_kernel": 3,
            "input_size": "full_size",
        },
        "domain_translation": {
            "architecture": "triplet_domain_translation",
            "domains": {
                "R": "real_old_photos",
                "X": "synthetic_degraded",
                "Y": "clean_target",
            },
            "translation_path": "R_to_X_to_Y",
            "vae_latent_dim": 256,
            "mapping_network_layers": 4,
        },
        "degradation_synthesis": {
            "blur_kernel_size": 7,
            "blur_sigma": 1.5,
            "noise_sigma": round(25.0 / 255.0, 6),
            "jpeg_quality": 40,
            "color_shift_range": 15,
            "color_shift_space": "LAB",
            "scratch_probability": 0.4,
        },
        "face_enhancement": {
            "enabled": face_enhance_enabled,
            "detector": "dlib_68_landmark",
            "num_faces": num_faces,
            "crop_padding_ratio": 0.3,
            "target_size": [256, 256],
            "blend_alpha": 0.8,
            "progressive_gan": True,
        },
        "hr_mode": hr_config,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build DeScratch restoration pipeline plan"
    )
    parser.add_argument("--input", required=True, help="Input JSON path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    plan = build_pipeline_plan(input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
