#!/usr/bin/env python3
"""Diffusers Noise Schedule Builder: comprehensive schedule analysis with image stats.

Includes scheduler config, SNR values, and image preprocessing information.
No model download required.
"""

import argparse
import json
import math
import os
import sys

import torch
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description="Build noise schedule analysis")
    parser.add_argument("--input", required=True, help="Input image file path")
    parser.add_argument("--output", required=True, help="Output JSON file path")
    parser.add_argument("--num_train_timesteps", type=int, default=1000, help="Total timesteps (default: 1000)")
    parser.add_argument("--beta_schedule", default="linear", help="Beta schedule (default: linear)")
    parser.add_argument("--num_inference_steps", type=int, default=50, help="Inference steps (default: 50)")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    from diffusers import DDPMScheduler
    from diffusers.image_processor import VaeImageProcessor

    scheduler = DDPMScheduler(
        num_train_timesteps=args.num_train_timesteps,
        beta_schedule=args.beta_schedule,
    )
    scheduler.set_timesteps(args.num_inference_steps)

    alphas = scheduler.alphas_cumprod

    # SNR in dB: 10 * log10(alpha / (1 - alpha))
    alpha_start = alphas[0].item()
    alpha_end = alphas[-1].item()
    snr_start = 10 * math.log10(alpha_start / (1 - alpha_start)) if alpha_start < 1 else 40.0
    snr_end = 10 * math.log10(alpha_end / (1 - alpha_end)) if alpha_end > 0 else -40.0

    # Image preprocessing
    processor = VaeImageProcessor(do_resize=False, do_normalize=True)
    image = Image.open(args.input).convert("RGB")
    image_tensor = processor.preprocess(image)

    result = {
        "schema": "diffusers_schedule_v1",
        "scheduler_class": "DDPMScheduler",
        "num_train_timesteps": scheduler.config.num_train_timesteps,
        "beta_schedule": scheduler.config.beta_schedule,
        "beta_start": scheduler.config.beta_start,
        "beta_end": scheduler.config.beta_end,
        "prediction_type": scheduler.config.prediction_type,
        "num_inference_steps": args.num_inference_steps,
        "inference_timesteps": scheduler.timesteps.tolist(),
        "alpha_cumprod_start": round(alpha_start, 4),
        "alpha_cumprod_end": round(alpha_end, 4),
        "snr_start_db": round(snr_start, 2),
        "snr_end_db": round(snr_end, 2),
        "image_file": os.path.basename(args.input),
        "image_height": image.height,
        "image_width": image.width,
        "image_channels": 3,
        "preprocessed_tensor_shape": list(image_tensor.shape),
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
