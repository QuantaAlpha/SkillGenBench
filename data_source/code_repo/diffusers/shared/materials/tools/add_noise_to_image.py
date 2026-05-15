#!/usr/bin/env python3
"""Diffusers Forward Diffusion: add noise to an image at a given timestep.

Uses DDPMScheduler and VaeImageProcessor. No model download required.
"""

import argparse
import os
import sys

import torch
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description="Add diffusion noise to image")
    parser.add_argument("--input", required=True, help="Input image file path")
    parser.add_argument("--output", required=True, help="Output noised image path")
    parser.add_argument("--timestep", type=int, default=500, help="Diffusion timestep (default: 500)")
    parser.add_argument("--num_train_timesteps", type=int, default=1000, help="Total timesteps (default: 1000)")
    parser.add_argument("--beta_schedule", default="linear", help="Beta schedule (default: linear)")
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

    processor = VaeImageProcessor(do_resize=False, do_normalize=True)

    image = Image.open(args.input).convert("RGB")
    image_tensor = processor.preprocess(image)  # [1, 3, H, W], range [-1, 1]

    noise = torch.randn_like(image_tensor)
    timesteps = torch.tensor([args.timestep], dtype=torch.long)

    noised = scheduler.add_noise(image_tensor, noise, timesteps)

    result_images = processor.postprocess(noised, output_type="pil")
    result_images[0].save(args.output)

    alpha = scheduler.alphas_cumprod[args.timestep].item()
    print(f"Saved: {args.output} (timestep={args.timestep}, alpha_cumprod={alpha:.4f})")


if __name__ == "__main__":
    main()
