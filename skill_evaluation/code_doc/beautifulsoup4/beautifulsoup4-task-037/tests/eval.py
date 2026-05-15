import os
import sys
import pytest
from bs4 import BeautifulSoup, Tag

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/root")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")

# Import the solution
sys.path.insert(0, ROOT_DIR)
import agent_output


class TestRenameTagPreservingContents:
    """Test suite for rename_tag_preserving_contents function"""

    def test_function_exists(self):
        """Verify the function exists"""
        assert hasattr(agent_output, 'rename_tag_preserving_contents')
        assert callable(agent_output.rename_tag_preserving_contents)

    def test_assigns_to_tag_name(self):
        """Eval check: Assigns to Tag.name"""
        # Create a tag and rename it
        soup = BeautifulSoup('<div>content</div>', 'html.parser')
        tag = soup.div
        original_id = id(tag)

        result = agent_output.rename_tag_preserving_contents(tag, 'span')

        # Verify Tag.name was assigned (same object, different name)
        assert result.name == 'span'
        assert id(result) == original_id  # Same object, modified in place

    def test_preserves_tag_contents_simple_text(self):
        """Eval check: Preserves tag contents - simple text"""
        soup = BeautifulSoup('<p>Hello World</p>', 'html.parser')
        tag = soup.p
        original_id = id(tag)

        result = agent_output.rename_tag_preserving_contents(tag, 'div')

        # Contents should be preserved AND object identity maintained
        assert result.string == 'Hello World'
        assert str(result) == '<div>Hello World</div>'
        assert id(result) == original_id, "Must modify tag in-place, not create new tag"

    def test_preserves_tag_contents_nested_tags(self):
        """Eval check: Preserves tag contents - nested tags"""
        soup = BeautifulSoup('<div><span>inner</span> text</div>', 'html.parser')
        tag = soup.div
        original_id = id(tag)

        result = agent_output.rename_tag_preserving_contents(tag, 'section')

        # Nested structure should be preserved AND object identity maintained
        assert result.name == 'section'
        assert result.span is not None
        assert result.span.string == 'inner'
        assert 'text' in result.get_text()
        assert id(result) == original_id, "Must modify tag in-place, not create new tag"

    def test_preserves_tag_contents_multiple_children(self):
        """Eval check: Preserves tag contents - multiple children"""
        soup = BeautifulSoup('<ul><li>one</li><li>two</li><li>three</li></ul>', 'html.parser')
        tag = soup.ul
        original_id = id(tag)

        result = agent_output.rename_tag_preserving_contents(tag, 'ol')

        # All children should be preserved AND object identity maintained
        assert result.name == 'ol'
        li_tags = result.find_all('li')
        assert len(li_tags) == 3
        assert li_tags[0].string == 'one'
        assert li_tags[1].string == 'two'
        assert li_tags[2].string == 'three'
        assert id(result) == original_id, "Must modify tag in-place, not create new tag"

    def test_preserves_attributes_single(self):
        """Eval check: Preserves attributes - single attribute"""
        soup = BeautifulSoup('<div id="test">content</div>', 'html.parser')
        tag = soup.div
        original_id = id(tag)

        result = agent_output.rename_tag_preserving_contents(tag, 'span')

        # Attributes should be preserved AND object identity maintained
        assert result.name == 'span'
        assert result.get('id') == 'test'
        assert str(result) == '<span id="test">content</span>'
        assert id(result) == original_id, "Must modify tag in-place, not create new tag"

    def test_preserves_attributes_multiple(self):
        """Eval check: Preserves attributes - multiple attributes"""
        soup = BeautifulSoup('<a href="url" class="link" target="_blank">Click</a>', 'html.parser')
        tag = soup.a
        original_id = id(tag)

        result = agent_output.rename_tag_preserving_contents(tag, 'button')

        # All attributes should be preserved AND object identity maintained
        assert result.name == 'button'
        assert result.get('href') == 'url'
        assert result.get('class') == ['link']
        assert result.get('target') == '_blank'
        assert result.string == 'Click'
        assert id(result) == original_id, "Must modify tag in-place, not create new tag"

    def test_returns_renamed_tag(self):
        """Eval check: Returns renamed tag"""
        soup = BeautifulSoup('<h1>Title</h1>', 'html.parser')
        tag = soup.h1
        original_id = id(tag)

        result = agent_output.rename_tag_preserving_contents(tag, 'h2')

        # Should return a Tag object with the new name AND same object identity
        assert isinstance(result, Tag)
        assert result.name == 'h2'
        assert result.string == 'Title'
        assert id(result) == original_id, "Must return the same tag object, modified in-place"

    def test_empty_tag(self):
        """Test with empty tag"""
        soup = BeautifulSoup('<div></div>', 'html.parser')
        tag = soup.div
        original_id = id(tag)

        result = agent_output.rename_tag_preserving_contents(tag, 'span')

        assert result.name == 'span'
        assert str(result) == '<span></span>'
        assert id(result) == original_id, "Must modify tag in-place, not create new tag"

    def test_tag_with_no_attributes(self):
        """Test tag without attributes"""
        soup = BeautifulSoup('<p>plain text</p>', 'html.parser')
        tag = soup.p
        original_id = id(tag)

        result = agent_output.rename_tag_preserving_contents(tag, 'div')

        assert result.name == 'div'
        assert result.attrs == {}
        assert result.string == 'plain text'
        assert id(result) == original_id, "Must modify tag in-place, not create new tag"

    def test_complex_nested_structure(self):
        """Test with complex nested structure"""
        html = '<div class="container"><h1>Title</h1><p>Paragraph <b>bold</b> text</p></div>'
        soup = BeautifulSoup(html, 'html.parser')
        tag = soup.div
        original_id = id(tag)

        result = agent_output.rename_tag_preserving_contents(tag, 'article')

        assert result.name == 'article'
        assert result.get('class') == ['container']
        assert result.h1.string == 'Title'
        assert result.p.b.string == 'bold'
        assert 'Paragraph' in result.p.get_text()
        assert id(result) == original_id, "Must modify tag in-place, not create new tag"

    def test_uses_tag_name_assignment(self):
        """Verify that the implementation uses Tag.name assignment"""
        # Read the source code to verify it uses Tag.name assignment
        with open(OUTPUT_FILE, 'r') as f:
            source_code = f.read()

        # Check that the code assigns to .name attribute
        assert '.name' in source_code, "Implementation should use Tag.name assignment"
        # Check for assignment pattern (allowing for whitespace)
        import re
        assert re.search(r'\.name\s*=', source_code), "Implementation should assign to Tag.name"

    def test_maintains_tree_position(self):
        """Eval check: Tag maintains its position in the document tree"""
        html = '<div><p id="first">First</p><p id="target">Target</p><p id="last">Last</p></div>'
        soup = BeautifulSoup(html, 'html.parser')
        target = soup.find('p', id='target')

        # Get parent before rename
        parent_before = target.parent

        # Rename the tag
        result = agent_output.rename_tag_preserving_contents(target, 'div')

        # Verify tag is still in the same position in the tree
        assert result.parent == parent_before, "Tag should remain in the same parent"
        assert result in parent_before.children, "Tag should still be a child of its parent"

        # Verify siblings are unchanged
        children = list(parent_before.children)
        # Filter out NavigableString (whitespace)
        tag_children = [c for c in children if hasattr(c, 'name')]
        assert len(tag_children) == 3, "Should still have 3 child tags"
        assert tag_children[1] == result, "Renamed tag should be in the middle position"

    def test_object_identity_preserved(self):
        """Eval check: The same tag object is modified, not replaced"""
        soup = BeautifulSoup('<b id="test">content</b>', 'html.parser')
        tag = soup.b

        # Store the object ID before renaming
        original_id = id(tag)

        # Rename the tag
        result = agent_output.rename_tag_preserving_contents(tag, 'strong')

        # Verify it's the same object (in-place modification)
        assert id(result) == original_id, "Should return the same object, modified in-place"
        assert result is tag, "Should be the exact same object reference"

    def test_does_not_create_new_tag(self):
        """Eval check: Implementation should not create a new tag object"""
        html = '<div><span class="test">nested <b>content</b></span></div>'
        soup = BeautifulSoup(html, 'html.parser')
        span = soup.span
        parent = span.parent

        # Count children before
        children_before = list(parent.children)

        # Rename
        result = agent_output.rename_tag_preserving_contents(span, 'p')

        # Count children after - should be the same
        children_after = list(parent.children)
        assert len(children_after) == len(children_before), "Should not add or remove children from parent"

        # Verify the renamed tag is still in the tree at the same position
        assert result in children_after, "Renamed tag should still be in parent's children"

        # Verify nested content is preserved (not just string)
        assert result.b is not None, "Nested <b> tag should be preserved"
        assert result.b.string == 'content', "Nested tag content should be preserved"
