# ScrapeGraphAI_gen01

## Task Description

Using the ScrapeGraphAI library, extract structured information from the local HTML file ScrapeGraphAI_gen01_input.html (a Wikipedia page) and write exactly one JSON object to ./outputs/extracted.json with no additional top-level wrapper and no extra keys beyond this schema: {"page_title": string, "lead_paragraph": string, "toc_top_level_headings": array of exactly 8 strings, "infobox_present": boolean, "infobox_caption": string|null}. The page_title must match the article title as displayed on the page; lead_paragraph must be the first non-empty prose paragraph in the article lead (not a hatnote or navigation text) with whitespace normalized to single spaces; toc_top_level_headings must be the first 8 top-level section headings in the page table-of-contents in the same order they appear; infobox_present must indicate whether an infobox exists; infobox_caption must be the infobox caption text if present, otherwise null.

## Expected Output

A single file at ./outputs/extracted.json containing one JSON object with exactly the five keys: page_title, lead_paragraph, toc_top_level_headings, infobox_present, infobox_caption. No other keys are allowed, no top-level "data" wrapper is allowed, toc_top_level_headings must contain exactly 8 items in stable order, and infobox_caption must be null when no caption is present.

## Runtime Interface

- Inputs: /workspace/input/ScrapeGraphAI_gen01_input.html
- Output directory: /workspace/output
- Expected output file: /workspace/output/extracted.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
