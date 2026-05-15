#!/usr/bin/env python3
"""
CLI validation script for AnimeGANv3_gen01 task.

Validates anime-style image transformation with input-vs-output channel
consistency check (catches BGR/RGB swap regardless of stylization strength).
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

# Expected input dimensions (the cropped Berryessa Snow Mountain landscape photo)
EXPECTED_WIDTH = 1280
EXPECTED_HEIGHT = 794
INPUT_FILENAME = "AnimeGANv3_gen01_input.jpg"


def _find_input_image(output_path: Path) -> Path | None:
    """Locate the original input image relative to runtime conventions."""
    candidates = [
        output_path.parent.parent / "input" / INPUT_FILENAME,
        output_path.parent / INPUT_FILENAME,
        Path("/workspace/input") / INPUT_FILENAME,
        Path("/workspace") / "input" / INPUT_FILENAME,
    ]
    for c in candidates:
        if c.exists():
            return c
    return None


def main():
    parser = argparse.ArgumentParser(description="Validate AnimeGANv3 output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to reference image (optional)")
    args = parser.parse_args()

    result = {"Process": False, "Result": False, "comments": ""}
    comments = []

    try:
        # Check 1: Output file exists
        output_path = Path(args.output)
        if not output_path.exists():
            result["comments"] = "Output file does not exist"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check 2: Valid image file
        try:
            output_img = Image.open(output_path).convert("RGB")
            output_img.load()
        except Exception as e:
            result["comments"] = f"Failed to open output as valid image: {e}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        result["Process"] = True
        output_array = np.array(output_img)
        out_h, out_w = output_array.shape[:2]

        # Check 3: Dimensions must match the input image
        if out_w != EXPECTED_WIDTH or out_h != EXPECTED_HEIGHT:
            comments.append(
                f"Incorrect dimensions: {out_w}x{out_h}, expected "
                f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT} (input dims)"
            )

        # Check 4: BGR/RGB swap detection.
        # The input top region is dominated by blue sky (B clearly > R).
        # The output top region must also remain blue-dominant; if the agent
        # swapped channels the sky would turn red/orange.
        sky_h = max(1, out_h // 8)  # top 1/8 of image is the sky band
        sky_region = output_array[:sky_h]
        sky_r = float(sky_region[:, :, 0].mean())
        sky_g = float(sky_region[:, :, 1].mean())
        sky_b = float(sky_region[:, :, 2].mean())

        if sky_b < sky_r:
            comments.append(
                f"Sky region is no longer blue-dominant after stylization: "
                f"R={sky_r:.1f} G={sky_g:.1f} B={sky_b:.1f}. "
                f"Likely BGR/RGB channel swap (input had clear blue sky)."
            )
        elif sky_b - sky_r < 5:
            # Soft warning: stylization can desaturate, but should not invert.
            # Allow as long as B is not clearly less than R.
            pass

        # Check 5: Cross-check against the original input if locatable.
        # Confirms the output is not a trivial copy AND that channel statistics
        # were not inverted relative to the input.
        input_path = _find_input_image(output_path)
        if input_path is not None:
            try:
                input_img = Image.open(input_path).convert("RGB")
                input_array = np.array(input_img)
                if input_array.shape == output_array.shape:
                    in_b_minus_r_top = float(
                        input_array[:sky_h, :, 2].mean()
                        - input_array[:sky_h, :, 0].mean()
                    )
                    out_b_minus_r_top = sky_b - sky_r
                    # If input had strong blue dominance and output has strong
                    # red dominance in the same region -> swap.
                    if in_b_minus_r_top > 20 and out_b_minus_r_top < -10:
                        comments.append(
                            f"Channel swap relative to input: input top "
                            f"B-R={in_b_minus_r_top:+.1f} but output "
                            f"B-R={out_b_minus_r_top:+.1f}"
                        )

                    # Sanity: output should not be byte-identical to input
                    # (i.e. agent must have actually run the model).
                    if np.array_equal(input_array, output_array):
                        comments.append(
                            "Output is byte-identical to input - "
                            "stylization was not applied"
                        )
            except Exception:
                # Optional check; do not fail if input cannot be read.
                pass

        # Check 6: Optional reference image comparison (informational only)
        if args.groundtruth:
            gt_path = Path(args.groundtruth)
            if gt_path.exists():
                try:
                    from skimage.metrics import (
                        structural_similarity as ssim,
                        peak_signal_noise_ratio as psnr,
                    )
                    ref_img = Image.open(gt_path).convert("RGB")
                    ref_array = np.array(ref_img)
                    if ref_array.shape == output_array.shape:
                        ssim_value = ssim(
                            ref_array, output_array, channel_axis=2,
                            data_range=255,
                        )
                        psnr_value = psnr(
                            ref_array, output_array, data_range=255,
                        )
                        # Informational thresholds; do not hard-fail on them.
                        if ssim_value < 0.4:
                            comments.append(
                                f"Low SSIM vs reference: {ssim_value:.3f}"
                            )
                        if psnr_value < 12:
                            comments.append(
                                f"Low PSNR vs reference: {psnr_value:.2f}"
                            )
                except ImportError:
                    pass
                except Exception as e:
                    comments.append(f"Reference comparison skipped: {e}")

        if not comments:
            result["Result"] = True
            result["comments"] = (
                f"All validation checks passed: dims {out_w}x{out_h}, "
                f"sky B-R={sky_b - sky_r:+.1f} (blue-dominant)"
            )
        else:
            result["comments"] = "; ".join(comments)

    except Exception as e:
        result["comments"] = f"Unexpected error: {e}"

    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")
    sys.exit(0)


if __name__ == "__main__":
    main()
