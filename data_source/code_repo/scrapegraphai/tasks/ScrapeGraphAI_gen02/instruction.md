# ScrapeGraphAI_gen02

## Task Description

Using the ScrapeGraphAI library, create a Python extractor that reads the local file `ScrapeGraphAI_gen02_input.html` (a Wikipedia page on DNA) and writes a single JSON object to `./outputs/dna_facts.json` with exactly these top-level keys in this exact order: `title`, `canonical_url`, `first_paragraph`, `toc`, `infobox`. The `title` must be a trimmed string; `canonical_url` must be the page canonical URL if present (otherwise an empty string); `first_paragraph` must be the first non-empty prose paragraph from the main article content with citations/footnote markers removed and whitespace normalized to single spaces; `toc` must be an array of objects ordered as they appear in the page, each with keys `level` (integer heading level), `number` (string section number if present else empty string), and `text` (trimmed heading text); and `infobox` must be an object with keys `image_alt` (string, empty if absent) and `key_values` (array of objects ordered top-to-bottom as shown, each with keys `key` and `value`, both trimmed, with internal whitespace normalized). Do not include any other keys anywhere in the output.

## Expected Output

One file at `./outputs/dna_facts.json` containing valid JSON for a single object (not an array) whose top-level keys are exactly `title`, `canonical_url`, `first_paragraph`, `toc`, `infobox` in that order, with `toc` and `infobox.key_values` preserving document order and with the specified trimming, whitespace normalization, and citation-marker removal applied.

## Runtime Interface

- Inputs: /workspace/input/ScrapeGraphAI_gen02_input.html
- Output directory: /workspace/output
- Expected output file: /workspace/output/dna_facts.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
