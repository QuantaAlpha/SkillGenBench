# Faker_gen02

## Task Description

Using the Faker library, generate exactly 100 Italian-localized fake names and save them to a plain text file. Each name must appear on its own line with no additional formatting, numbering, or delimiters. The names should reflect authentic Italian naming conventions including appropriate use of Italian given names, surnames, and any diacritical marks typical of Italian orthography. The output file must contain exactly 100 lines, with each line containing one complete name in the format typically used for Italian personal names.

## Expected Output

A plain text file containing exactly 100 lines, where each line contains a single Italian-localized fake name. The names should demonstrate authentic Italian naming patterns with proper capitalization, appropriate Italian given names and surnames, and correct use of any diacritical marks. The file should have no header, no line numbers, no delimiters between name components beyond standard spacing, and no trailing blank lines.

## Runtime Interface

- Inputs: /workspace/input (no preloaded input file required)
- Output directory: /workspace/output
- Expected output file: /workspace/output/italian_names.txt
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
