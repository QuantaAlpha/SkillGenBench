#!/usr/bin/env python3
"""DeScratch restoration config builder: generate pipeline configuration for old photo restoration.

Builds a complete restoration configuration following the Bringing-Old-Photos-Back-to-Life
pipeline architecture:

Pipeline stages:
1. **Scratch Detection** (optional): U-Net scratch detector → binary mask → inpainting
2. **Global Restoration**: Triplet domain translation (R→X→Y)
   - R = real old photos, X = synthetic degraded, Y = clean
   - VAE encodes to latent space, mapping network translates between domains
3. **Face Enhancement** (optional): dlib 68-landmark detection → crop with padding_ratio 0.3
   → progressive GAN at 256×256 → alpha blend back (blend_alpha=0.8)

Key parameters encoded from the codebase:
- Global restoration input: longest side = 256, pad to multiple of 16
- Scratch mask binarization: threshold = 0.5
- Degradation synthesis: blur(k=7, σ=1.5) + noise(σ=25/255) + JPEG(Q=40) + color_shift(±15 LAB)
- Face crop: padding_ratio = 0.3, target_size = 256×256
- HR mode: patch_size = 256, overlap = 64

Outputs a JSON configuration file.
"""

import argparse
import json
import math
import os
import sys

import cv2
import numpy as np


def _pad_to_multiple(value: int, multiple: int = 16) -> int:
    return int(math.ceil(value / multiple) * multiple)


def build_restoration_config(
    image_path: str,
    with_scratch: bool = True,
    hr_mode: bool = False,
    face_enhance: bool = True,
) -> dict:
    """Build restoration pipeline configuration for an old photo.

    Analyzes the image and produces a config dict matching the
    Bringing-Old-Photos-Back-to-Life pipeline conventions.
    """
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Cannot read image: {image_path}")

    original_h, original_w = img.shape[:2]

    # Global restoration input dimensions
    if original_h >= original_w:
        global_h = 256
        global_w = int(round(original_w * 256 / original_h))
    else:
        global_w = 256
        global_h = int(round(original_h * 256 / original_w))

    padded_h = _pad_to_multiple(global_h, 16)
    padded_w = _pad_to_multiple(global_w, 16)

    # Face detection (basic Haar cascade as proxy for dlib 68-landmark)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
    num_faces = len(faces)

    # Determine if face enhancement is needed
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

    # Build the triplet domain translation config
    # R (real old) → X (synthetic degraded) → Y (clean)
    domain_translation = {
        "architecture": "triplet_domain_translation",
        "domains": {
            "R": "real_old_photos",
            "X": "synthetic_degraded",
            "Y": "clean_target",
        },
        "translation_path": "R_to_X_to_Y",
        "vae_latent_dim": 256,
        "mapping_network_layers": 4,
    }

    # Degradation synthesis parameters (used in training, documented for reference)
    degradation_synthesis = {
        "blur_kernel_size": 7,
        "blur_sigma": 1.5,
        "noise_sigma": round(25.0 / 255.0, 6),
        "jpeg_quality": 40,
        "color_shift_range": 15,
        "color_shift_space": "LAB",
        "scratch_probability": 0.4,
    }

    # Face enhancement config
    face_config = {
        "enabled": face_enhance_enabled,
        "detector": "dlib_68_landmark",
        "num_faces_detected": num_faces,
        "crop_padding_ratio": 0.3,
        "target_size": [256, 256],
        "blend_alpha": 0.8,
        "progressive_gan": True,
    }

    # Scratch detection config
    scratch_config = {
        "enabled": with_scratch,
        "binarize_threshold": 0.5,
        "morph_close_kernel": 3,
        "morph_open_kernel": 3,
        "morph_cleanup_sequence": "close_then_open",
        "input_size": "full_size",
    }

    return {
        "schema": "descratch_restoration_config_v1",
        "source_file": os.path.basename(image_path),
        "original_height": original_h,
        "original_width": original_w,
        "global_input_height": global_h,
        "global_input_width": global_w,
        "padded_height": padded_h,
        "padded_width": padded_w,
        "padding_multiple": 16,
        "resized_longest_side": 256,
        "domain_translation": domain_translation,
        "degradation_synthesis": degradation_synthesis,
        "scratch_detection": scratch_config,
        "face_enhancement": face_config,
        "hr_mode": hr_config,
        "pipeline_stages": _build_stage_list(with_scratch, face_enhance_enabled, hr_mode),
    }


def _build_stage_list(with_scratch: bool, face_enhance: bool, hr_mode: bool) -> list:
    """Build ordered list of pipeline stages."""
    stages = []
    if with_scratch:
        stages.append("scratch_detection")
        stages.append("scratch_inpainting")
    stages.append("global_restoration")
    if face_enhance:
        stages.append("face_detection")
        stages.append("face_enhancement")
        stages.append("face_blending")
    if hr_mode:
        stages.append("hr_patch_processing")
    return stages


def main():
    parser = argparse.ArgumentParser(
        description="Build restoration config for DeScratch pipeline"
    )
    parser.add_argument("--input", required=True, help="Input image file path")
    parser.add_argument("--output", required=True, help="Output JSON config path")
    parser.add_argument("--with-scratch", action="store_true", default=True,
                        help="Enable scratch detection (default: True)")
    parser.add_argument("--no-scratch", dest="with_scratch", action="store_false",
                        help="Disable scratch detection")
    parser.add_argument("--hr", action="store_true", help="Enable high-resolution mode")
    parser.add_argument("--no-face", action="store_true", help="Disable face enhancement")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    result = build_restoration_config(
        args.input,
        with_scratch=args.with_scratch,
        hr_mode=args.hr,
        face_enhance=not args.no_face,
    )

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output}")
    print(f"  Pipeline: {' → '.join(result['pipeline_stages'])}")
    print(f"  Faces: {result['face_enhancement']['num_faces_detected']}")


if __name__ == "__main__":
    main()
