# Tag Renaming with Content Preservation

This is a basic calibration task.

Implement a function rename_tag_preserving_contents(tag: Tag, new_name: str) -> Tag that renames a BeautifulSoup tag while preserving all of its contents (including nested tags and text) and attributes. The renamed tag must maintain its position in the document tree.

**Requirements:**
- Preserve all child elements and text nodes
- Preserve all tag attributes
- Maintain the tag's position in the document tree
- Return the renamed tag object
- The solution must work with nested structures and complex content

## Output

Create a file called agent_output.py with your implementation.

Optional extension (not evaluated): rename all tags matching a predicate while preserving tree structure and attributes.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
