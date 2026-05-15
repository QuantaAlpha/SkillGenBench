#!/usr/bin/env python3
"""
Stegano_01 Solution: Embed watermark in PNG image using LSB steganography.

Task: Given an input PNG image, embed the watermark text "stegano" and save output.
"""

import argparse
from stegano import lsb


def main():
    parser = argparse.ArgumentParser(description="Embed watermark in image")
    parser.add_argument("--input", required=True, help="Path to input PNG image")
    parser.add_argument("--output", required=True, help="Path to output PNG image")
    parser.add_argument("--watermark", default="stegano", help="Watermark text to embed")
    args = parser.parse_args()

    # Embed watermark using LSB
    secret_image = lsb.hide(args.input, args.watermark)
    secret_image.save(args.output)
    print(f"✅ Watermark '{args.watermark}' embedded successfully!")
    print(f"📁 Output saved to: {args.output}")


if __name__ == "__main__":
    main()
