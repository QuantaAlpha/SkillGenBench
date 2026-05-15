#!/usr/bin/env python3
"""Build a deterministic style-transfer run plan from repo conventions."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


DEFAULT_RESOURCE_DIR = "data"
CONTENT_IMAGES_DIR = f"{DEFAULT_RESOURCE_DIR}/content-images"
STYLE_IMAGES_DIR = f"{DEFAULT_RESOURCE_DIR}/style-images"
OUTPUT_IMAGES_DIR = f"{DEFAULT_RESOURCE_DIR}/output-images"
IMG_FORMAT = (4, ".jpg")

NUM_ITERATIONS = {
    "lbfgs": 1000,
    "adam": 3000,
}

RECOMMENDED_WEIGHTS = {
    ("lbfgs", "content"): (1e5, 3e4, 1e0),
    ("lbfgs", "style"): (1e5, 1e1, 1e-1),
    ("lbfgs", "random"): (1e5, 1e3, 1e0),
    ("adam", "content"): (1e5, 1e5, 1e-1),
    ("adam", "style"): (1e5, 1e2, 1e-1),
    ("adam", "random"): (1e5, 1e2, 1e-1),
}


def generate_out_img_name(config: dict) -> str:
    prefix = (
        Path(config["content_img_name"]).stem
        + "_"
        + Path(config["style_img_name"]).stem
    )
    suffix = (
        f'_o_{config["optimizer"]}'
        f'_i_{config["init_method"]}'
        f'_h_{config["height"]}'
        f'_m_{config["model"]}'
        f'_cw_{config["content_weight"]}'
        f'_sw_{config["style_weight"]}'
        f'_tv_{config["tv_weight"]}'
        f'{IMG_FORMAT[1]}'
    )
    return prefix + suffix


def build_plan(input_path: Path) -> dict:
    request = json.loads(input_path.read_text(encoding="utf-8"))
    optimizer = request["optimizer"]
    init_method = request["init_method"]
    model = request["model"]
    height = int(request["height"])
    content_img_name = request["content_img_name"]
    style_img_name = request["style_img_name"]

    content_weight, style_weight, tv_weight = RECOMMENDED_WEIGHTS[(optimizer, init_method)]
    output_subdir = f"combined_{Path(content_img_name).stem}_{Path(style_img_name).stem}"

    config = {
        "content_img_name": content_img_name,
        "style_img_name": style_img_name,
        "optimizer": optimizer,
        "init_method": init_method,
        "height": height,
        "model": model,
        "content_weight": float(content_weight),
        "style_weight": float(style_weight),
        "tv_weight": float(tv_weight),
    }

    return {
        "source_file": input_path.name,
        "optimizer": optimizer,
        "init_method": init_method,
        "model": model,
        "height": height,
        "content_images_dir": CONTENT_IMAGES_DIR,
        "style_images_dir": STYLE_IMAGES_DIR,
        "output_images_dir": OUTPUT_IMAGES_DIR,
        "output_subdir": output_subdir,
        "final_output_name": generate_out_img_name(config),
        "expected_iterations": NUM_ITERATIONS[optimizer],
        "recommended_content_weight": float(content_weight),
        "recommended_style_weight": float(style_weight),
        "recommended_tv_weight": float(tv_weight),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build style transfer run plan")
    parser.add_argument("--input", required=True, help="Input JSON path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    plan = build_plan(input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
