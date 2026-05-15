#!/usr/bin/env python3
"""Diffusers Schedule Info Extractor: output scheduler config and noise schedule stats as JSON.

No model download required.
"""

import argparse
import json
import os
import sys

import torch


def main():
    parser = argparse.ArgumentParser(description="Extract diffusion scheduler info")
    parser.add_argument("--output", required=True, help="Output JSON file path")
    parser.add_argument("--num_train_timesteps", type=int, default=1000, help="Total timesteps (default: 1000)")
    parser.add_argument("--beta_schedule", default="linear", help="Beta schedule (default: linear)")
    parser.add_argument("--num_inference_steps", type=int, default=50, help="Inference steps (default: 50)")
    args = parser.parse_args()

    from diffusers import DDPMScheduler

    scheduler = DDPMScheduler(
        num_train_timesteps=args.num_train_timesteps,
        beta_schedule=args.beta_schedule,
    )

    scheduler.set_timesteps(args.num_inference_steps)

    alphas = scheduler.alphas_cumprod
    mid_idx = len(alphas) // 2

    result = {
        "scheduler_class": "DDPMScheduler",
        "num_train_timesteps": scheduler.config.num_train_timesteps,
        "beta_schedule": scheduler.config.beta_schedule,
        "beta_start": scheduler.config.beta_start,
        "beta_end": scheduler.config.beta_end,
        "prediction_type": scheduler.config.prediction_type,
        "num_inference_steps": args.num_inference_steps,
        "timesteps": scheduler.timesteps.tolist(),
        "alpha_cumprod_start": round(alphas[0].item(), 4),
        "alpha_cumprod_end": round(alphas[-1].item(), 4),
        "alpha_cumprod_mid": round(alphas[mid_idx].item(), 4),
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
