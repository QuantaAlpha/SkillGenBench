#!/usr/bin/env python3
"""AnimeGANv3 style catalog: generate a JSON report of available styles and model metadata.

Scans a directory for AnimeGANv3 ONNX model files and extracts metadata.
If no models are found, generates a catalog of known built-in styles with
their standard metadata (style name, category, recommended input size, color space).
"""

import argparse
import json
import os
import sys

# Built-in style catalog — these are the styles distributed with AnimeGANv3.
# Each entry documents the style's inference requirements.
BUILTIN_STYLES = [
    {
        "style_name": "Hayao",
        "category": "landscape",
        "description": "Hayao Miyazaki (Studio Ghibli) anime style",
        "recommended_input_size": 512,
        "alignment_multiple": 8,
        "color_space": "BGR",
        "normalization": [-1.0, 1.0],
        "model_format": "onnx",
    },
    {
        "style_name": "Shinkai",
        "category": "landscape",
        "description": "Makoto Shinkai style with vivid colors",
        "recommended_input_size": 512,
        "alignment_multiple": 8,
        "color_space": "BGR",
        "normalization": [-1.0, 1.0],
        "model_format": "onnx",
    },
    {
        "style_name": "Disney",
        "category": "portrait",
        "description": "Disney cartoon style face transformation",
        "recommended_input_size": 512,
        "alignment_multiple": 8,
        "color_space": "BGR",
        "normalization": [-1.0, 1.0],
        "model_format": "onnx",
    },
    {
        "style_name": "USA_cartoon",
        "category": "portrait",
        "description": "American cartoon style face transformation",
        "recommended_input_size": 512,
        "alignment_multiple": 8,
        "color_space": "BGR",
        "normalization": [-1.0, 1.0],
        "model_format": "onnx",
    },
    {
        "style_name": "Arcane",
        "category": "portrait",
        "description": "Netflix Arcane style face transformation",
        "recommended_input_size": 512,
        "alignment_multiple": 8,
        "color_space": "BGR",
        "normalization": [-1.0, 1.0],
        "model_format": "onnx",
    },
    {
        "style_name": "Kpop",
        "category": "portrait",
        "description": "K-pop style face transformation",
        "recommended_input_size": 512,
        "alignment_multiple": 8,
        "color_space": "BGR",
        "normalization": [-1.0, 1.0],
        "model_format": "onnx",
    },
    {
        "style_name": "Sketch",
        "category": "portrait",
        "description": "Portrait sketch style",
        "recommended_input_size": 512,
        "alignment_multiple": 8,
        "color_space": "BGR",
        "normalization": [-1.0, 1.0],
        "model_format": "onnx",
    },
    {
        "style_name": "Ghibli_c1",
        "category": "portrait",
        "description": "Studio Ghibli character style (c1 variant)",
        "recommended_input_size": 512,
        "alignment_multiple": 8,
        "color_space": "BGR",
        "normalization": [-1.0, 1.0],
        "model_format": "onnx",
    },
    {
        "style_name": "Pixar",
        "category": "portrait",
        "description": "Pixar 3D cartoon style",
        "recommended_input_size": 512,
        "alignment_multiple": 8,
        "color_space": "BGR",
        "normalization": [-1.0, 1.0],
        "model_format": "onnx",
    },
    {
        "style_name": "Oil_painting",
        "category": "portrait",
        "description": "Oil painting portrait style",
        "recommended_input_size": 512,
        "alignment_multiple": 8,
        "color_space": "BGR",
        "normalization": [-1.0, 1.0],
        "model_format": "onnx",
    },
]


def build_catalog(model_dir: str = None) -> dict:
    """Build a style catalog.

    If model_dir is given and contains .onnx files, scans them.
    Otherwise returns the built-in catalog.
    """
    discovered_models = []
    if model_dir and os.path.isdir(model_dir):
        for fname in sorted(os.listdir(model_dir)):
            if fname.endswith(".onnx"):
                fpath = os.path.join(model_dir, fname)
                size_mb = round(os.path.getsize(fpath) / (1024 * 1024), 2)
                discovered_models.append({
                    "filename": fname,
                    "size_mb": size_mb,
                })

    landscape_styles = [s for s in BUILTIN_STYLES if s["category"] == "landscape"]
    portrait_styles = [s for s in BUILTIN_STYLES if s["category"] == "portrait"]

    return {
        "schema": "animeganv3_style_catalog_v1",
        "total_styles": len(BUILTIN_STYLES),
        "landscape_count": len(landscape_styles),
        "portrait_count": len(portrait_styles),
        "preprocessing": {
            "alignment_multiple": 8,
            "color_space": "BGR",
            "normalization_range": [-1.0, 1.0],
            "tensor_layout": "NCHW",
            "dtype": "float32",
        },
        "styles": BUILTIN_STYLES,
        "discovered_models": discovered_models,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Generate AnimeGANv3 style catalog report"
    )
    parser.add_argument("--output", required=True, help="Output JSON file path")
    parser.add_argument(
        "--model-dir", default=None,
        help="Directory to scan for .onnx model files (optional)"
    )
    args = parser.parse_args()

    catalog = build_catalog(args.model_dir)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output} ({catalog['total_styles']} styles, "
          f"{len(catalog['discovered_models'])} models discovered)")


if __name__ == "__main__":
    main()
