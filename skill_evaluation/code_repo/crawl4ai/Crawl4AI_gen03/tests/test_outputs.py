#!/usr/bin/env python3
"""
CLI validation script for Crawl4AI_gen03 task.
Validates markdown extraction from Wikipedia HTML with proper filtering.
"""

import argparse
import json
import re
import sys
from pathlib import Path


def parse_args():
    parser = argparse.ArgumentParser(description="Validate Crawl4AI markdown extraction")
    parser.add_argument("--output", required=True, help="Path to output markdown file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", required=False, help="Unused reference path")
    return parser.parse_args()


def check_atx_headings(content):
    """Return all ATX-style headings (^#{1,6}\\s+...)."""
    heading_pattern = re.compile(r'^#{1,6}\s+.+', re.MULTILINE)
    return heading_pattern.findall(content)


def check_navigation_phrases(content):
    """Return a list of Wikipedia navigation phrases that must NOT appear."""
    navigation_patterns = [
        r'\bJump to navigation\b',
        r'\bJump to search\b',
        r'\bFrom Wikipedia, the free encyclopedia\b',
        r'\bNavigation menu\b',
        r'\bPersonal tools\b',
        r'\bPrint/export\b',
        r'\bIn other projects\b',
        r'\bHidden categories\b',
        r'\bThis page was last edited\b',
        r'\bPrivacy policy\b',
        r'\bAbout Wikipedia\b',
        r'\bCookie statement\b',
    ]
    found = []
    for pattern in navigation_patterns:
        found.extend(re.findall(pattern, content, re.IGNORECASE))
    return found


def check_citation_links(content):
    """Return citation references found in the markdown."""
    citation_patterns = [
        r'\[.*?\]\(#cite[_-]note[_-].*?\)',
        r'\[.*?\]\(#cite[_-]ref[_-].*?\)',
        r'\[\d+\]',
    ]
    citations = []
    for pattern in citation_patterns:
        citations.extend(re.findall(pattern, content))
    return citations


def check_paragraph_count(content):
    """Count markdown paragraphs (non-empty lines that aren't headings or list items)."""
    lines = content.split('\n')
    paragraphs = 0
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith('#'):
            continue
        if stripped.startswith('-') or stripped.startswith('*'):
            continue
        if stripped.startswith('```'):
            continue
        paragraphs += 1
    return paragraphs


def main():
    args = parse_args()

    result = {"Process": False, "Result": False, "comments": ""}
    comments = []

    output_path = Path(args.output)
    if not output_path.exists():
        result["comments"] = f"Output file not found: {args.output}"
        with open(args.result, "a") as f:
            f.write(json.dumps(result) + "\n")
        sys.exit(0)

    try:
        content = output_path.read_text(encoding="utf-8")
    except Exception as e:
        result["comments"] = f"Failed to read output file: {e}"
        with open(args.result, "a") as f:
            f.write(json.dumps(result) + "\n")
        sys.exit(0)

    if not content.strip():
        result["Process"] = True
        result["comments"] = "Output file is empty"
        with open(args.result, "a") as f:
            f.write(json.dumps(result) + "\n")
        sys.exit(0)

    result["Process"] = True

    headings = check_atx_headings(content)
    citations = check_citation_links(content)
    paragraphs = check_paragraph_count(content)
    nav_phrases = check_navigation_phrases(content)

    if len(headings) < 3:
        comments.append(f"Heading count {len(headings)} < 3")
    if paragraphs < 5:
        comments.append(f"Paragraph count {paragraphs} < 5")
    if len(citations) < 2:
        comments.append(f"Citation count {len(citations)} < 2")
    if nav_phrases:
        comments.append(
            f"Found {len(nav_phrases)} navigation phrase(s) that should be filtered out: {nav_phrases[:3]}"
        )

    if comments:
        result["comments"] = "; ".join(comments)
    else:
        result["Result"] = True
        result["comments"] = (
            f"All checks passed: {len(headings)} headings, {paragraphs} paragraphs, "
            f"{len(citations)} citations, 0 navigation phrases"
        )

    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")
    sys.exit(0)


if __name__ == "__main__":
    main()
