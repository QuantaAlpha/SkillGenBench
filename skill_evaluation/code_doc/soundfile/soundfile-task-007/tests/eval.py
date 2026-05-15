"""
Test cases for soundfile_task_007: Audio Format Compatibility Validation

This test file supports both local testing and Docker testing via the TEST_ROOT_DIR
environment variable. By default, it uses /root (Docker mode).

Local testing:
    TEST_ROOT_DIR=/path/to/solution pytest tests/eval.py

Docker testing:
    pytest tests/eval.py
"""

import os
import sys
import ast
import importlib
from typing import Dict, Tuple

import pytest
import soundfile as sf

# Support both local and Docker testing
ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/root")
OUTPUT_FILE = os.path.join(ROOT_DIR, "agent_output.py")

EXPECTED_COMBINATIONS = [
    ("FLAC", "VORBIS"),
    ("WAV", "PCM_24"),
    ("OGG", "VORBIS"),
    ("FLAC", "PCM_16"),
    ("MP3", "MPEG_LAYER_III"),
]


def load_source() -> str:
    assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"
    with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
        return f.read()


def parse_tree() -> ast.AST:
    source = load_source()
    try:
        return ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"agent_output.py contains invalid Python syntax: {e}")


def import_agent_module():
    sys.path.insert(0, ROOT_DIR)
    try:
        if "agent_output" in sys.modules:
            del sys.modules["agent_output"]
        module = importlib.import_module("agent_output")
        return module
    finally:
        sys.path.pop(0)


def get_result(module) -> Dict[Tuple[str, str], bool]:
    assert hasattr(module, "validate_audio_format_compatibility"), (
        "agent_output.py must define validate_audio_format_compatibility()"
    )

    fn = module.validate_audio_format_compatibility
    assert callable(fn), "validate_audio_format_compatibility must be callable"

    result = fn()
    assert isinstance(result, dict), "validate_audio_format_compatibility() must return a dict"
    return result


def compute_expected_results():
    return {
        combo: sf.check_format(*combo)
        for combo in EXPECTED_COMBINATIONS
    }


def find_check_format_calls(tree: ast.AST):
    calls = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute) and func.attr == "check_format":
                calls.append(node)
            elif isinstance(func, ast.Name) and func.id == "check_format":
                calls.append(node)
    return calls


def contains_forbidden_file_io(tree: ast.AST):
    forbidden_names = {"open", "SoundFile", "write", "read", "reads", "blocks"}
    hits = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name) and func.id in forbidden_names:
                hits.append(func.id)
            elif isinstance(func, ast.Attribute) and func.attr in forbidden_names:
                hits.append(func.attr)

    return hits


def find_literal_result_dict(tree: ast.AST):
    """
    Flag suspicious hardcoded dictionaries whose keys are the exact benchmark tuples.
    This does not catch every possible hardcoding trick, but it blocks the simplest form.
    """
    target_keys = set(EXPECTED_COMBINATIONS)

    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            keys = []
            for k in node.keys:
                if (
                    isinstance(k, ast.Tuple)
                    and len(k.elts) == 2
                    and all(isinstance(elt, ast.Constant) and isinstance(elt.value, str) for elt in k.elts)
                ):
                    keys.append((k.elts[0].value, k.elts[1].value))
            if set(keys) == target_keys:
                # Check whether values are literal booleans only
                if all(isinstance(v, ast.Constant) and isinstance(v.value, bool) for v in node.values):
                    return True
    return False


class TestImplementation:
    """Tests for soundfile_task_007."""

    def test_file_exists(self):
        assert os.path.exists(OUTPUT_FILE), f"agent_output.py not found at {OUTPUT_FILE}"

    def test_file_not_empty(self):
        source = load_source()
        assert source.strip(), "agent_output.py is empty"

    def test_syntax_valid(self):
        parse_tree()  # fails if invalid

    def test_imports_soundfile(self):
        tree = parse_tree()
        imported_soundfile = False

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "soundfile":
                        imported_soundfile = True
            elif isinstance(node, ast.ImportFrom):
                if node.module == "soundfile":
                    imported_soundfile = True

        assert imported_soundfile, "Solution must import soundfile"

    def test_required_function_exists(self):
        module = import_agent_module()
        assert hasattr(module, "validate_audio_format_compatibility"), (
            "Must define validate_audio_format_compatibility()"
        )

    def test_check_format_is_actually_called(self):
        tree = parse_tree()
        calls = find_check_format_calls(tree)
        assert calls, "Solution must call soundfile.check_format()"

    def test_no_file_io_operations(self):
        tree = parse_tree()
        hits = contains_forbidden_file_io(tree)
        assert not hits, (
            "Do not perform file I/O or audio file creation. "
            f"Found suspicious calls: {sorted(set(hits))}"
        )

    def test_not_literal_hardcoded_result_dict(self):
        tree = parse_tree()
        assert not find_literal_result_dict(tree), (
            "Do not hardcode the final result dictionary with literal boolean values; "
            "compute results using soundfile.check_format()."
        )

    def test_returns_dict_with_exact_keys(self):
        module = import_agent_module()
        result = get_result(module)

        assert set(result.keys()) == set(EXPECTED_COMBINATIONS), (
            "Returned dict must contain exactly these five keys: "
            f"{EXPECTED_COMBINATIONS}"
        )
        assert len(result) == 5, "Returned dict must contain exactly 5 items"

    def test_all_values_are_booleans(self):
        module = import_agent_module()
        result = get_result(module)

        for key, value in result.items():
            assert isinstance(key, tuple), f"Key must be a tuple, got {type(key)}"
            assert len(key) == 2, f"Key must be a 2-tuple, got {key}"
            assert all(isinstance(part, str) for part in key), f"Tuple elements must be strings, got {key}"
            assert isinstance(value, bool), f"Value for {key} must be bool, got {type(value)}"

    def test_matches_runtime_soundfile_ground_truth(self):
        module = import_agent_module()
        result = get_result(module)
        expected = compute_expected_results()

        assert result == expected, (
            "Returned compatibility results do not match soundfile.check_format() "
            "in the current environment.\n"
            f"Expected: {expected}\n"
            f"Got:      {result}"
        )

    def test_expected_documented_cases_are_handled(self):
        """
        Keep a small documented sanity check for combinations explicitly shown or implied
        by the official docs, without baking in environment-specific MP3 assumptions.
        """
        expected = compute_expected_results()

        # Explicit examples from docs
        assert expected[("WAV", "PCM_24")] is True, "soundfile docs show WAV + PCM_24 is valid"
        assert expected[("FLAC", "VORBIS")] is False, "soundfile docs show FLAC + VORBIS is invalid"

        # FLAC-compatible subtypes listed in docs include PCM_16
        assert expected[("FLAC", "PCM_16")] is True, "FLAC + PCM_16 should be valid"

        # OGG is the OGG container format and libsndfile supports Ogg/Vorbis
        assert expected[("OGG", "VORBIS")] is True, "OGG + VORBIS should be valid"