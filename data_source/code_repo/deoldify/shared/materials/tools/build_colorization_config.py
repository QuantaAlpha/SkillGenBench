#!/usr/bin/env python3
"""DeOldify colorization configuration builder.

Generates a complete JSON configuration for colorization, including
model selection, render parameters, LAB color space settings, and
post-processing options.

This script encapsulates DeOldify's internal conventions:
- LAB color space: L channel from input (luminance), AB channels predicted by model
- Normalization to [-1, 1] for the L channel
- post_process=True removes watermark
- Specific saturation adjustment per model type
"""

import argparse
import json
import os
import sys

import cv2
import numpy as np


def build_config(
    image_path: str,
    model_type: str = "Stable",
    render_factor: int = None,
    post_process: bool = True,
    watermarked: bool = False,
) -> dict:
    """Build a complete colorization configuration.

    Args:
        image_path: Path to input image
        model_type: One of Artistic, Stable, Video
        render_factor: Override render_factor (None = use model default)
        post_process: Enable post-processing (removes watermark)
        watermarked: Whether output should be watermarked
    """
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Cannot read image: {image_path}")

    height, width = img.shape[:2]

    # Convert to LAB to analyze L channel
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l_channel = lab[:, :, 0]

    # L channel statistics (DeOldify uses L channel as model input)
    l_mean = round(float(np.mean(l_channel)), 4)
    l_std = round(float(np.std(l_channel)), 4)

    # Normalize L channel to [-1, 1] (DeOldify's internal convention)
    l_normalized = l_channel.astype(np.float32) / 127.5 - 1.0
    l_norm_min = round(float(np.min(l_normalized)), 6)
    l_norm_max = round(float(np.max(l_normalized)), 6)

    # Model defaults
    model_defaults = {
        "Artistic": {"render_factor": 35, "backbone": "resnet34", "saturation_adjust": 1.3},
        "Stable": {"render_factor": 35, "backbone": "resnet101", "saturation_adjust": 1.0},
        "Video": {"render_factor": 21, "backbone": "resnet101", "saturation_adjust": 1.0},
    }

    if model_type not in model_defaults:
        raise ValueError(f"Unknown model: {model_type}")

    defaults = model_defaults[model_type]
    if render_factor is None:
        render_factor = defaults["render_factor"]

    processing_size = render_factor * 16

    return {
        "schema": "deoldify_config_v1",
        "source_file": os.path.basename(image_path),
        "image_height": height,
        "image_width": width,
        "model_type": model_type,
        "model_backbone": defaults["backbone"],
        "render_factor": render_factor,
        "processing_size": processing_size,
        "processing_formula": "render_factor * 16",
        "color_space": "LAB",
        "color_space_detail": {
            "input_channel": "L (luminance from original image)",
            "predicted_channels": "A, B (chrominance predicted by model)",
            "l_normalization": "[-1, 1] via L / 127.5 - 1.0",
        },
        "l_channel_stats": {
            "mean": l_mean,
            "std": l_std,
            "normalized_min": l_norm_min,
            "normalized_max": l_norm_max,
        },
        "post_process": post_process,
        "watermarked": watermarked,
        "saturation_adjust": defaults["saturation_adjust"],
        "output_format": "RGB",
    }


def main():
    parser = argparse.ArgumentParser(
        description="Build DeOldify colorization configuration"
    )
    parser.add_argument("--input", required=True, help="Input image file path")
    parser.add_argument("--output", required=True, help="Output JSON config path")
    parser.add_argument("--model", default="Stable",
                        choices=["Artistic", "Stable", "Video"],
                        help="Model type (default: Stable)")
    parser.add_argument("--render_factor", type=int, default=None,
                        help="Override render_factor")
    parser.add_argument("--no-post-process", action="store_true",
                        help="Disable post-processing")
    parser.add_argument("--watermarked", action="store_true",
                        help="Enable watermark in output")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    config = build_config(
        image_path=args.input,
        model_type=args.model,
        render_factor=args.render_factor,
        post_process=not args.no_post_process,
        watermarked=args.watermarked,
    )

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output} (model={config['model_type']}, "
          f"render_factor={config['render_factor']}, "
          f"processing_size={config['processing_size']}px)")


if __name__ == "__main__":
    main()
