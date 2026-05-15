#!/usr/bin/env python3
"""Extract metadata (title, links, images) from a local HTML file using ScrapeGraphAI's cleanup_html."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from scrapegraphai.utils.cleanup_html import cleanup_html


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract HTML metadata via ScrapeGraphAI")
    parser.add_argument("--input", required=True, help="Input HTML file path")
    parser.add_argument("--output", required=True, help="Output JSON file path")
    parser.add_argument(
        "--base-url",
        default="https://example.com",
        help="Base URL for resolving relative links (default: https://example.com)",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    html_content = input_path.read_text(encoding="utf-8")
    title, minimized_body, link_urls, image_urls, script_content = cleanup_html(
        html_content, args.base_url
    )

    metadata = {
        "source_file": input_path.name,
        "title": title,
        "link_count": len(link_urls),
        "links": link_urls,
        "image_count": len(image_urls),
        "images": image_urls,
        "has_script_data": len(script_content) > 0,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
