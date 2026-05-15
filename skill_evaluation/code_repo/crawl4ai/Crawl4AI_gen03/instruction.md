# Crawl4AI_gen03

## Task Description

Using the Crawl4AI library, extract the main article content from the provided Wikipedia HTML file into a clean markdown document optimized for AI consumption. The output must contain only the core article text with headings and paragraphs, excluding all navigation menus, sidebar elements, table of contents links, language selection boxes, footer content, and external site navigation. Preserve all inline citation reference links in their original anchor format. The markdown should use standard ATX-style headings with proper hierarchy and maintain paragraph structure without including any Wikipedia UI chrome or metadata sections.

## Expected Output

A markdown file containing the filtered Wikipedia article content with ATX-style headings, body paragraphs, and preserved citation anchor links. The file must exclude navigation elements, sidebars, table of contents, language links, footer sections, and any Wikipedia interface elements. Headings should follow a consistent hierarchy starting from level 1 or 2, and citation references should appear as inline markdown links with their original anchor format intact.

## Runtime Interface

- Inputs: /workspace/input/Crawl4AI_gen03_input.html
- Output directory: /workspace/output
- Expected output file: /workspace/output/article_content.md
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
