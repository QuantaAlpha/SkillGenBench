#!/usr/bin/env python3
"""
Faker_02 Solution: Generate 5 fake company records.

Task: Generate 5 company data with columns: Company Name, Address, Phone
Output: CSV file
"""

import argparse
import csv
from faker import Faker


def main():
    parser = argparse.ArgumentParser(description="Generate fake company data")
    parser.add_argument("--output", required=True, help="Path to output CSV file")
    parser.add_argument("--count", type=int, default=5, help="Number of companies to generate")
    parser.add_argument("--seed", type=int, help="Random seed for reproducibility")
    args = parser.parse_args()

    fake = Faker()
    if args.seed is not None:
        Faker.seed(args.seed)

    print(f"⚙️ Generating {args.count} fake company records...")

    with open(args.output, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Company Name', 'Address', 'Phone'])
        
        for _ in range(args.count):
            company = fake.company()
            address = fake.address().replace('\n', ', ')
            phone = fake.phone_number()
            writer.writerow([company, address, phone])

    print(f"✅ Generated {args.count} company records successfully!")
    print(f"📁 Output saved to: {args.output}")


if __name__ == "__main__":
    main()
