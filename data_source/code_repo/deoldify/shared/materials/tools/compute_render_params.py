#!/usr/bin/env python3
"""DeOldify render parameter calculator.

Computes optimal render_factor and actual processing resolution for colorization.

The core formula (Skill-exclusive knowledge):
    processing_size = render_factor * 16

The render_factor controls the resolution at which the image is processed by
the neural network. Higher values = better quality but more memory/slower.

Model-specific recommended render_factors:
    - Artistic: 35 (default), range [10, 45]
    - Stable:   35 (default), range [10, 45]
    - Video:    21 (default), range [10, 45]
"""

import argparse
import json
import os
import sys

import cv2
import numpy as np


# Model configurations with render_factor ranges and defaults
MODEL_CONFIGS = {
    "Artistic": {
        "backbone": "resnet34",
        "default_render_factor": 35,
        "min_render_factor": 10,
        "max_render_factor": 45,
        "gan_training_pct": 0.32,
        "gan_training_hours": 12.5,
        "description": "Highest quality and vibrance",
    },
    "Stable": {
        "backbone": "resnet101",
        "default_render_factor": 35,
        "min_render_factor": 10,
        "max_render_factor": 45,
        "gan_training_pct": 0.07,
        "gan_training_hours": 3.0,
        "description": "Best for landscapes and portraits",
    },
    "Video": {
        "backbone": "resnet101",
        "default_render_factor": 21,
        "min_render_factor": 10,
        "max_render_factor": 45,
        "gan_training_pct": 0.022,
        "gan_training_hours": 1.0,
        "description": "Optimized for smooth video",
    },
}


def compute_params(
    image_path: str = None,
    image_height: int = None,
    image_width: int = None,
    model_type: str = "Stable",
    render_factor: int = None,
) -> dict:
    """Compute render parameters for DeOldify colorization.

    Either image_path or (image_height, image_width) must be provided.
    """
    if image_path:
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Cannot read image: {image_path}")
        image_height, image_width = img.shape[:2]
        source_file = os.path.basename(image_path)
    else:
        if not image_height or not image_width:
            raise ValueError("Must provide image_path or (image_height, image_width)")
        source_file = None

    if model_type not in MODEL_CONFIGS:
        raise ValueError(f"Unknown model: {model_type}. Choose from: {list(MODEL_CONFIGS.keys())}")

    config = MODEL_CONFIGS[model_type]

    # Use provided render_factor or compute optimal one
    if render_factor is None:
        render_factor = config["default_render_factor"]

    # Clamp to valid range
    render_factor = max(config["min_render_factor"],
                        min(config["max_render_factor"], render_factor))

    # Core formula: processing_size = render_factor * 16
    processing_size = render_factor * 16

    # Compute scale factors
    scale_h = processing_size / image_height
    scale_w = processing_size / image_width
    effective_scale = min(scale_h, scale_w)

    # Estimated VRAM usage (rough approximation)
    # Based on render_factor squared * channels * batch * overhead
    estimated_vram_mb = round((processing_size ** 2) * 3 * 4 / (1024 * 1024) * 8, 1)

    result = {
        "schema": "deoldify_render_params_v1",
        "model_type": model_type,
        "model_backbone": config["backbone"],
        "model_description": config["description"],
        "gan_training_pct": config["gan_training_pct"],
        "gan_training_hours": config["gan_training_hours"],
        "image_height": image_height,
        "image_width": image_width,
        "render_factor": render_factor,
        "render_factor_range": [config["min_render_factor"], config["max_render_factor"]],
        "processing_size": processing_size,
        "processing_formula": "render_factor * 16",
        "scale_factor_height": round(scale_h, 4),
        "scale_factor_width": round(scale_w, 4),
        "effective_scale": round(effective_scale, 4),
        "estimated_vram_mb": estimated_vram_mb,
    }

    if source_file:
        result["source_file"] = source_file

    return result


def main():
    parser = argparse.ArgumentParser(
        description="Compute DeOldify render parameters"
    )
    parser.add_argument("--input", default=None, help="Input image file path")
    parser.add_argument("--height", type=int, default=None, help="Image height (if no --input)")
    parser.add_argument("--width", type=int, default=None, help="Image width (if no --input)")
    parser.add_argument("--model", default="Stable",
                        choices=["Artistic", "Stable", "Video"],
                        help="Model type (default: Stable)")
    parser.add_argument("--render_factor", type=int, default=None,
                        help="Override render_factor (default: model-specific)")
    parser.add_argument("--output", required=True, help="Output JSON report path")
    args = parser.parse_args()

    if not args.input and (not args.height or not args.width):
        print("Error: provide --input or both --height and --width", file=sys.stderr)
        sys.exit(1)

    if args.input and not os.path.isfile(args.input):
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    result = compute_params(
        image_path=args.input,
        image_height=args.height,
        image_width=args.width,
        model_type=args.model,
        render_factor=args.render_factor,
    )

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output} (render_factor={result['render_factor']}, "
          f"processing_size={result['processing_size']}px)")


if __name__ == "__main__":
    main()
