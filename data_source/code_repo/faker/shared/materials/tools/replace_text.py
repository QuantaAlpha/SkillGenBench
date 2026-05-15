#!/usr/bin/env python3
"""
Faker_03 Solution: Replace text with fake text.

Task: Replace input text content with fake text.
Output: Text file with faker-generated content (lorem ipsum style).
"""

import argparse
from faker import Faker


def main():
    parser = argparse.ArgumentParser(description="Replace text with fake text")
    parser.add_argument("--input", required=True, help="Path to input text file")
    parser.add_argument("--output", required=True, help="Path to output text file")
    parser.add_argument("--seed", type=int, help="Random seed for reproducibility")
    args = parser.parse_args()

    fake = Faker()
    if args.seed is not None:
        Faker.seed(args.seed)

    # Read input to count paragraphs
    with open(args.input, 'r', encoding='utf-8') as f:
        original_content = f.read()
    
    original_paragraphs = [p for p in original_content.split('\n\n') if p.strip()]
    print(f"📥 Input has {len(original_paragraphs)} paragraphs")

    # Generate fake text with similar structure
    fake_paragraphs = []
    for i, _ in enumerate(original_paragraphs):
        # Generate varied fake text
        fake_paragraphs.append(fake.paragraph(nb_sentences=5))

    fake_content = '\n\n'.join(fake_paragraphs)

    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(fake_content)

    print(f"✅ Replaced text with fake content successfully!")
    print(f"📁 Output saved to: {args.output}")


if __name__ == "__main__":
    main()
