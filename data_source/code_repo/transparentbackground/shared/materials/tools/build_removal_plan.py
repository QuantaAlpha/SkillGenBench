#!/usr/bin/env python3
"""Build a deterministic background removal pipeline plan using
TransparentBackground (InSPyReNet) conventions."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


# Model configurations from transparent-background codebase
MODEL_CONFIGS = {
    "fast": {
        "backbone": "res2net50_v1b_26w_4s",
        "inference_backend": "onnx",
    },
    "base": {
        "backbone": "res2net50_v1b_26w_4s",
        "inference_backend": "pytorch",
    },
}

# ImageNet normalization constants used by InSPyReNet
NORMALIZE_MEAN = [0.485, 0.456, 0.406]
NORMALIZE_STD = [0.229, 0.224, 0.225]

# Output type → channel count mapping
OUTPUT_CHANNELS = {
    "rgba": 4,
    "map": 1,
    "green": 3,
    "blur": 3,
    "overlay": 4,
    "white": 3,
}


def build_plan(input_path: Path) -> dict:
    payload = json.loads(input_path.read_text(encoding="utf-8"))

    image_name = payload["image_name"]
    image_width = int(payload["image_width"])
    image_height = int(payload["image_height"])
    model_type = payload["model_type"]
    output_type = payload["output_type"]
    target_resolution = int(payload["target_resolution"])
    jit = bool(payload.get("jit", False))

    # Aspect ratio
    aspect_ratio = round(image_width / image_height, 4)

    # Resize to fit target_resolution on longest side
    longest = max(image_width, image_height)
    scale = target_resolution / longest
    resized_width = round(image_width * scale)
    resized_height = round(image_height * scale)

    # Model config
    config = MODEL_CONFIGS[model_type]

    # Output filename: stem + "_" + output_type + ".png"
    stem = Path(image_name).stem
    output_filename = f"{stem}_{output_type}.png"

    # Output channels
    out_channels = OUTPUT_CHANNELS.get(output_type, 4)

    return {
        "schema": "transparent_background_plan_v1",
        "source_file": input_path.name,
        "image_name": image_name,
        "original_width": image_width,
        "original_height": image_height,
        "aspect_ratio": aspect_ratio,
        "target_resolution": target_resolution,
        "resized_width": resized_width,
        "resized_height": resized_height,
        "model_type": model_type,
        "model_backbone": config["backbone"],
        "inference_backend": config["inference_backend"],
        "input_normalize_mean": NORMALIZE_MEAN,
        "input_normalize_std": NORMALIZE_STD,
        "output_type": output_type,
        "output_channels": out_channels,
        "output_filename": output_filename,
        "alpha_refine": "guided_filter",
        "jit_enabled": jit,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build TransparentBackground removal plan"
    )
    parser.add_argument("--input", required=True, help="Input JSON path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    plan = build_plan(input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
