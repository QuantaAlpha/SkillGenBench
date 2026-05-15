# ScrapeGraphAI_gen02

## Task Description

Using the ScrapeGraphAI library, extract the complete hierarchical section structure from the provided Wikipedia HTML document on the History of the Internet and output it as a nested JSON file. Each section in the hierarchy must include the section title, its heading level as a numeric indicator, any text content belonging directly to that section (excluding subsection content), and a list of nested subsections following the same structure recursively. The output must preserve the document's heading hierarchy exactly as it appears in the HTML, with top-level sections at level 1, their immediate subsections at level 2, and so forth. Save the resulting hierarchical structure to a JSON file that can be traversed to reconstruct the document's complete organizational outline.

## Expected Output

A JSON file containing a nested tree structure representing the Wikipedia article's section hierarchy. The root should be an array or object containing top-level sections, where each section is represented as an object with keys: section_title (string), level (integer starting at 1), text_content (string containing only the text directly under this heading before any subsections), and subsections (array of nested section objects following the same schema). The structure must accurately reflect the Wikipedia article's multi-level heading organization, with sections like "Precursors", "Merging the networks and creating the Internet", and their respective subsections properly nested according to their HTML heading levels.

## Runtime Interface

- Inputs: /workspace/input/ScrapeGraphAI_gen02_input.html
- Output directory: /workspace/output
- Expected output file: /workspace/output/sections.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
