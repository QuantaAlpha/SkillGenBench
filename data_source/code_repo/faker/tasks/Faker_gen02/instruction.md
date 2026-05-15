# Faker_gen02

## Task Description

Using the Faker library, read the student-records spec in Faker_gen02_input.txt only as contextual guidance for test data realism, then generate a single JSON file containing a JSON array of exactly 30 fake user profile objects; each object must have exactly these keys in this exact order: username, email, ipv4, user_agent, with username as a lowercase handle-like string (no spaces), email in standard email form, ipv4 as a valid dotted-quad IPv4 address, and user_agent as a realistic browser user agent string; do not include any other fields and do not output newline-delimited JSON.

## Expected Output

One file named profiles.json containing a single valid JSON array of length 30, where each array element is an object with exactly four fields in order: username, email, ipv4, user_agent; values must be non-empty, ipv4 must be IPv4 dotted-quad format, and the JSON must not be NDJSON or wrapped in any additional top-level structure.

## Runtime Interface

- Inputs: /workspace/input/Faker_gen02_input.txt
- Output directory: /workspace/output
- Expected output file: /workspace/output/profiles.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
