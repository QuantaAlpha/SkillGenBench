#!/usr/bin/env python3
"""Stegano_02: Extract hidden watermark from image."""

import argparse
from stegano import lsb

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    print(f"📥 Loading image: {args.input}")
    message = lsb.reveal(args.input)
    
    print(f"💬 Extracted message: {message}")
    
    with open(args.output, 'w') as f:
        f.write(message if message else "")
    
    print(f"✅ Saved to: {args.output}")

if __name__ == "__main__":
    main()
