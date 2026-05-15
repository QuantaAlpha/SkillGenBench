"""Shared helpers for SKILL.md post-processing.

Single source of truth for `fix_skill_frontmatter`, used by naive_prompt,
SkillNet-main, AutoSkill-main, skill-creator v1/v1.5/v2, and evoskill.
"""

from __future__ import annotations

import re


def strip_think_blocks(text: str) -> str:
    """Remove <think>...</think> reasoning blocks emitted by some models."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def strip_code_fences(text: str) -> str:
    """Remove wrapping ```lang ... ``` code fences around skill content."""
    stripped = text.strip()
    if stripped.startswith("```"):
        first_nl = stripped.find("\n")
        if first_nl != -1:
            stripped = stripped[first_nl + 1:]
        else:
            stripped = stripped[3:]
        stripped = stripped.strip()
    if stripped.endswith("```"):
        stripped = stripped[:-3].strip()
    return stripped


def fix_skill_frontmatter(content: str, task_id: str, repo_name: str) -> str:
    """Ensure SKILL.md has ONLY `name` + `description` YAML frontmatter.

    - Renames `title` → `name` and `summary` → `description` if needed.
    - Drops any other top-level keys (version, tags, id, triggers, examples,
      runtime, entry, author, inputs, …) so the output complies with the
      Claude Code skill loader's strict schema.
    - Inserts missing name / description with slug-based defaults.
    """
    stripped = strip_think_blocks(strip_code_fences(content))
    slug = task_id.lower().replace("_", "-")
    default_desc = f"Skill for {repo_name} ({task_id})."

    if not stripped.startswith("---"):
        return f"---\nname: {slug}\ndescription: {default_desc}\n---\n\n{stripped}\n"
    end = stripped.find("---", 3)
    if end == -1:
        return f"---\nname: {slug}\ndescription: {default_desc}\n---\n\n{stripped[3:].strip()}\n"

    fm = stripped[3:end]
    after = stripped[end + 3:].strip()

    name_val: str | None = None
    desc_val: str | None = None
    current_key: str | None = None
    current_value_parts: list[str] = []

    def _finalize(key: str | None, parts: list[str]) -> None:
        nonlocal name_val, desc_val
        if not key:
            return
        val = "\n".join(parts).strip()
        if key in ("name", "title") and name_val is None:
            name_val = val
        elif key in ("description", "summary") and desc_val is None:
            desc_val = val

    for line in fm.splitlines():
        if not line.strip():
            continue
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*)\s*:\s*(.*)$", line)
        if m:
            _finalize(current_key, current_value_parts)
            current_key = m.group(1)
            current_value_parts = [m.group(2)]
        elif line.startswith((" ", "\t")) and current_key:
            current_value_parts.append(line)
    _finalize(current_key, current_value_parts)

    if not name_val:
        name_val = slug
    if not desc_val:
        desc_val = default_desc

    # Strip surrounding quotes if the model wrote `name: "foo"` style.
    for q in ('"', "'"):
        if name_val.startswith(q) and name_val.endswith(q) and len(name_val) >= 2:
            name_val = name_val[1:-1]
        if desc_val.startswith(q) and desc_val.endswith(q) and len(desc_val) >= 2:
            desc_val = desc_val[1:-1]

    # Collapse multi-line values to one line — avoids YAML block-scalar ambiguity.
    name_val = " ".join(name_val.split())
    desc_val = " ".join(desc_val.split())

    return f"---\nname: {name_val}\ndescription: {desc_val}\n---\n\n{after}\n"
