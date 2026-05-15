#!/usr/bin/env python3
"""Build a deterministic patch report using ISR image tiling semantics."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def pad_patch(image_patch: np.ndarray, padding_size: int, channel_last: bool = True) -> np.ndarray:
    if channel_last:
        return np.pad(
            image_patch,
            ((padding_size, padding_size), (padding_size, padding_size), (0, 0)),
            "edge",
        )
    return np.pad(
        image_patch,
        ((0, 0), (padding_size, padding_size), (padding_size, padding_size)),
        "edge",
    )


def unpad_patches(image_patches: np.ndarray, padding_size: int) -> np.ndarray:
    return image_patches[:, padding_size:-padding_size, padding_size:-padding_size, :]


def split_image_into_overlapping_patches(
    image_array: np.ndarray, patch_size: int, padding_size: int = 2
) -> tuple[np.ndarray, tuple[int, int, int]]:
    xmax, ymax, _ = image_array.shape
    x_remainder = xmax % patch_size
    y_remainder = ymax % patch_size

    x_extend = (patch_size - x_remainder) % patch_size
    y_extend = (patch_size - y_remainder) % patch_size

    extended_image = np.pad(image_array, ((0, x_extend), (0, y_extend), (0, 0)), "edge")
    padded_image = pad_patch(extended_image, padding_size, channel_last=True)

    xmax, ymax, _ = padded_image.shape
    patches = []

    x_lefts = range(padding_size, xmax - padding_size, patch_size)
    y_tops = range(padding_size, ymax - padding_size, patch_size)

    for x in x_lefts:
        for y in y_tops:
            x_left = x - padding_size
            y_top = y - padding_size
            x_right = x + patch_size + padding_size
            y_bottom = y + patch_size + padding_size
            patches.append(padded_image[x_left:x_right, y_top:y_bottom, :])

    return np.array(patches), padded_image.shape


def stich_together(
    patches: np.ndarray,
    padded_image_shape: tuple[int, int, int],
    target_shape: tuple[int, int, int],
    padding_size: int = 4,
) -> np.ndarray:
    xmax, ymax, _ = padded_image_shape
    patches = unpad_patches(patches, padding_size)
    patch_size = patches.shape[1]
    n_patches_per_row = ymax // patch_size

    complete_image = np.zeros((xmax, ymax, 3))

    row = -1
    col = 0
    for i in range(len(patches)):
        if i % n_patches_per_row == 0:
            row += 1
            col = 0
        complete_image[
            row * patch_size : (row + 1) * patch_size,
            col * patch_size : (col + 1) * patch_size,
            :,
        ] = patches[i]
        col += 1
    return complete_image[0 : target_shape[0], 0 : target_shape[1], :]


def build_report(image_array: np.ndarray, source_file: str, patch_size: int, padding_size: int) -> dict:
    original_shape = list(image_array.shape)
    x_extend = (patch_size - (image_array.shape[0] % patch_size)) % patch_size
    y_extend = (patch_size - (image_array.shape[1] % patch_size)) % patch_size
    extended_shape = [image_array.shape[0] + x_extend, image_array.shape[1] + y_extend, image_array.shape[2]]

    patches, padded_shape = split_image_into_overlapping_patches(
        image_array=image_array,
        patch_size=patch_size,
        padding_size=padding_size,
    )
    stitched = stich_together(
        patches=patches,
        padded_image_shape=padded_shape,
        target_shape=image_array.shape,
        padding_size=padding_size,
    )
    stitched_uint8 = stitched.astype(np.uint8)
    center_idx = patches.shape[1] // 2

    return {
        "schema": "isr_patch_report_v1",
        "source_file": source_file,
        "patch_size": patch_size,
        "padding_size": padding_size,
        "padding_mode": "edge",
        "patch_order": "row-major",
        "original_shape": original_shape,
        "x_extend": int(x_extend),
        "y_extend": int(y_extend),
        "extended_shape": extended_shape,
        "padded_shape": list(padded_shape),
        "patch_grid": [extended_shape[0] // patch_size, extended_shape[1] // patch_size],
        "num_patches": int(len(patches)),
        "patch_shape": list(patches.shape[1:]),
        "first_patch_top_left_rgb": patches[0, 0, 0, :].astype(int).tolist(),
        "first_patch_center_rgb": patches[0, center_idx, center_idx, :].astype(int).tolist(),
        "last_patch_bottom_right_rgb": patches[-1, -1, -1, :].astype(int).tolist(),
        "patch_red_sums": patches[:, :, :, 0].sum(axis=(1, 2)).astype(int).tolist(),
        "stitched_matches_original": bool(np.array_equal(stitched_uint8, image_array)),
        "stitched_channel_sums": stitched_uint8.sum(axis=(0, 1)).astype(int).tolist(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build an ISR patch report")
    parser.add_argument("--input", required=True, help="Path to input image")
    parser.add_argument("--output", required=True, help="Path to output JSON")
    parser.add_argument("--patch-size", type=int, default=3)
    parser.add_argument("--padding-size", type=int, default=1)
    args = parser.parse_args()

    image_path = Path(args.input)
    output_path = Path(args.output)
    image_array = np.array(Image.open(image_path).convert("RGB"))
    report = build_report(
        image_array=image_array,
        source_file=image_path.name,
        patch_size=args.patch_size,
        padding_size=args.padding_size,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
