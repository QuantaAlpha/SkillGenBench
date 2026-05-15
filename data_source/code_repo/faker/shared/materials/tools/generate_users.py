#!/usr/bin/env python3
"""Faker_01: Generate 100 fake users with Username and Email."""

import argparse
import pandas as pd
from faker import Faker

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--count", type=int, default=100)
    args = parser.parse_args()

    print(f"🔧 Generating {args.count} fake users...")
    fake = Faker()
    
    data = []
    for _ in range(args.count):
        data.append({
            "Username": fake.user_name(),
            "Email": fake.email()
        })
    
    df = pd.DataFrame(data)
    df.to_csv(args.output, index=False)
    
    print(f"✅ Generated {args.count} users to: {args.output}")

if __name__ == "__main__":
    main()
