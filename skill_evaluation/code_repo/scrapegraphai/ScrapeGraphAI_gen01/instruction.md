# ScrapeGraphAI_gen01

## Task Description

Using the ScrapeGraphAI library, extract the hierarchical section structure from the provided Wikipedia HTML document on artificial neural networks and produce a nested JSON tree that mirrors the document's heading hierarchy. Each section node must contain exactly three keys: "title" (the heading text), "content" (the paragraph text immediately following the heading, excluding subsections), and "children" (an array of nested section nodes). The output must preserve depth-first traversal order matching the document structure, with top-level sections appearing in document order and subsections nested under their parent sections. Write the result to a JSON file with proper indentation.

## Expected Output

A JSON file containing a hierarchical tree structure where the root is an array of top-level section objects. Each section object must have exactly three keys: "title" (string), "content" (string, may be empty if no immediate paragraph follows), and "children" (array of section objects, may be empty for leaf sections). The nesting must accurately reflect the HTML heading hierarchy (h1, h2, h3, etc.), with sections appearing in depth-first document order. All section titles and content must be extracted from the Wikipedia page on artificial neural networks.

## Runtime Interface

- Inputs: /workspace/input/ScrapeGraphAI_gen01_input.html
- Output directory: /workspace/output
- Expected output file: /workspace/output/sections.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
