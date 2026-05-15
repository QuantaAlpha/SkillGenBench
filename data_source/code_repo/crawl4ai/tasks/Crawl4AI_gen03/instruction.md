# Crawl4AI_gen03

## Task Description

Using the Crawl4AI library, convert the provided Wikipedia HTML page into a single markdown file that contains only the main article narrative about machine learning (including its section headings and paragraphs) while filtering out page chrome and boilerplate (table of contents, infobox/sidebar tables, navigation boxes, footer, and reference-list sections), and preserve inline citation markers in the text as bracketed numbers (for example, [1], [2]) wherever they appear in the article body; write the result as UTF-8 markdown to a single file.

## Expected Output

One UTF-8 `.md` file containing clean, article-only markdown extracted from `Crawl4AI_gen03_input.html`, with readable headings and paragraphs for the machine learning article, no ToC/infobox/navbox/reference-list boilerplate, and inline citation markers preserved in bracketed-numeral form.

## Runtime Interface

- Inputs: /workspace/input/Crawl4AI_gen03_input.html
- Output directory: /workspace/output
- Expected output file: /workspace/output/filtered_article.md
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
