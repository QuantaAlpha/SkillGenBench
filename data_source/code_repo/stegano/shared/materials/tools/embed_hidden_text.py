#!/usr/bin/env python3
"""Stegano_03: Embed 'hidden_text' watermark into image."""

import argparse
from stegano import lsb

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--message", default="hidden_text")
    args = parser.parse_args()

    print(f"📥 Loading image: {args.input}")
    print(f"💬 Embedding message: {args.message}")
    
    secret = lsb.hide(args.input, args.message)
    secret.save(args.output)
    
    print(f"✅ Saved to: {args.output}")

if __name__ == "__main__":
    main()
