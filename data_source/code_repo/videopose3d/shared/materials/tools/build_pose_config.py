#!/usr/bin/env python3
"""Build a deterministic 3D pose estimation pipeline configuration
using VideoPose3D conventions."""

from __future__ import annotations

import argparse
import json
import math
from functools import reduce
from pathlib import Path


# Human3.6M 17-joint skeleton parent indices.
# Joint ordering: Hip(0), RHip(1), RKnee(2), RFoot(3), LHip(4), LKnee(5),
# LFoot(6), Spine(7), Thorax(8), Neck/Nose(9), Head(10), LShoulder(11),
# LElbow(12), LWrist(13), RShoulder(14), RElbow(15), RWrist(16).
# Parent of root (Hip) is -1.
H36M_SKELETON_PARENTS = [-1, 0, 1, 2, 0, 4, 5, 0, 7, 8, 9, 8, 11, 12, 8, 14, 15]


def compute_receptive_field(filter_widths: list[int]) -> int:
    """Compute receptive field of VideoPose3D temporal convolution model.

    The receptive field is the product of all filter widths.
    Each convolution with filter width w effectively increases
    the temporal extent by factor w due to strided/dilated design.
    """
    return reduce(lambda a, b: a * b, filter_widths, 1)


def build_config(input_path: Path) -> dict:
    payload = json.loads(input_path.read_text(encoding="utf-8"))

    keypoint_source = payload["keypoint_source"]
    architecture = payload["architecture"]
    causal = bool(payload["causal"])
    num_joints = int(payload["num_joints"])
    channels = int(payload["channels"])
    fps = int(payload["input_video_fps"])

    # Input/output feature dimensions
    in_features = num_joints * 2   # 2D (x, y) per joint
    out_features = num_joints * 3  # 3D (x, y, z) per joint

    # Receptive field
    receptive_field = compute_receptive_field(architecture)

    # Skeleton
    skeleton_parents = H36M_SKELETON_PARENTS[:num_joints]
    num_bones = num_joints - 1

    # Chunk length equals receptive field
    chunk_length_frames = receptive_field

    return {
        "schema": "videopose3d_config_v1",
        "source_file": input_path.name,
        "keypoint_source": keypoint_source,
        "num_joints_in": num_joints,
        "in_features": in_features,
        "out_features": out_features,
        "channels": channels,
        "architecture": architecture,
        "num_blocks": len(architecture),
        "causal": causal,
        "receptive_field": receptive_field,
        "skeleton_parents": skeleton_parents,
        "num_bones": num_bones,
        "output_dim": 3,
        "coordinate_system": "camera_frame",
        "fps": fps,
        "chunk_length_frames": chunk_length_frames,
        "padding_type": "replicate",
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build VideoPose3D pipeline configuration"
    )
    parser.add_argument("--input", required=True, help="Input JSON path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    config = build_config(input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
