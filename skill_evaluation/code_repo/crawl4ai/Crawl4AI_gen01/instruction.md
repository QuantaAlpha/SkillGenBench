# Crawl4AI_gen01

## Task Description

Using the Crawl4AI library, convert the raw HTML file Crawl4AI_gen01_input.html into a markdown document without using browser rendering, ensuring that all Wikipedia-specific structural elements are preserved including data tables with proper column alignment, citation reference brackets, internal anchor links, and the complete heading hierarchy. The conversion must bypass any caching mechanisms to guarantee fresh processing of the HTML content. Save the resulting markdown to a file that maintains Wikipedia's complex nested list structures, preserves all reference link targets with their anchor identifiers, and formats multi-column tables using pipe delimiters with proper alignment markers.

## Expected Output

A markdown file containing the complete converted content from the Wikipedia COVID-19 pandemic HTML page. The output must preserve all data tables using pipe-delimited markdown table syntax with alignment markers, maintain citation reference numbers in square brackets, keep all internal anchor links with their hash identifiers intact, and reproduce the exact heading hierarchy using hash symbols. List structures must preserve their nesting levels, and reference sections must maintain their link targets with proper anchor formatting.

## Runtime Interface

- Inputs: /workspace/input/Crawl4AI_gen01_input.html
- Output directory: /workspace/output
- Expected output file: /workspace/output/output.md
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
