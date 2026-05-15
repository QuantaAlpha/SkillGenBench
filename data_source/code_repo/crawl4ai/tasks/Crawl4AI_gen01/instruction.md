# Crawl4AI_gen01

## Task Description

Using the Crawl4AI library, convert the provided offline HTML file of a Wikipedia article (`Crawl4AI_gen01_input.html`) into a single markdown document that contains only the main article content (title, lead, section headings, paragraphs, lists, and any in-article tables), while excluding page chrome such as site navigation, header/footer, sidebars, edit/tool links, and unrelated boilerplate; the markdown must preserve heading hierarchy with `#` syntax, render lists as proper markdown lists, and represent HTML tables as markdown tables (pipe table format) instead of leaving raw HTML.

## Expected Output

One UTF-8 `.md` file containing the cleaned, main-article markdown derived from `Crawl4AI_gen01_input.html`, with normalized markdown headings, paragraphs, lists, and pipe-style markdown tables; it must not include Wikipedia navigation/footer/sidebar boilerplate or raw HTML table tags.

## Runtime Interface

- Inputs: /workspace/input/Crawl4AI_gen01_input.html
- Output directory: /workspace/output
- Expected output file: /workspace/output/article.md
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
