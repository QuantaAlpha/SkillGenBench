from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

IGNORE_PATTERNS = shutil.ignore_patterns(".DS_Store", "__pycache__")

RUN_ID_RE = re.compile(r"^\d{8}-\d{6}$")


def get_run_id(cli_arg: str | None = None) -> str:
    """Resolve run_id: CLI arg > REPO2SKILL_RUN_ID env var > auto-timestamp YYYYMMDD-HHMMSS."""
    if cli_arg:
        return cli_arg.strip()
    env = os.environ.get("REPO2SKILL_RUN_ID", "").strip()
    if env:
        return env
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def _looks_like_run_dir(path: Path) -> bool:
    return any((path / source).is_dir() for source in ("code_repo", "code_doc", "domain_knowledge_doc"))


def latest_run_id(parent_dir: Path) -> str | None:
    """Return the most recent run-id subdir under parent_dir, or None.

    Run ids were originally timestamp-only, but historical benchmark outputs
    also use named ids such as ``20260430-unified``.  A non-timestamp directory
    is accepted only when it has the generated-skills source layout beneath it,
    which prevents model-name directories from being mistaken for run ids.
    """
    if not parent_dir.exists() or not parent_dir.is_dir():
        return None
    timestamped = sorted(
        (
            p.name
            for p in parent_dir.iterdir()
            if p.is_dir() and RUN_ID_RE.match(p.name) and _looks_like_run_dir(p)
        ),
        reverse=True,
    )
    if timestamped:
        return timestamped[0]
    named = sorted(
        (
            p
            for p in parent_dir.iterdir()
            if p.is_dir() and p.name != "legacy" and _looks_like_run_dir(p)
        ),
        key=lambda p: (p.stat().st_mtime, p.name),
        reverse=True,
    )
    return named[0].name if named else None


@dataclass(frozen=True)
class ResolvedSkillPackage:
    leaf_dir: Path
    package_dir: Path
    skill_file: Path
    package_name: str
    layout: str


def sanitize_package_name(name: str, fallback: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", (name or "").strip()).strip("-")
    return cleaned or fallback


def extract_frontmatter_name(text: str) -> str | None:
    match = re.search(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
    if not match:
        return None
    for line in match.group(1).splitlines():
        if line.startswith("name:"):
            return line.split(":", 1)[1].strip().strip("'\"")
    return None


def package_name_from_skill_text(text: str, fallback: str) -> str:
    return sanitize_package_name(extract_frontmatter_name(text) or fallback, fallback)


def package_name_from_skill_file(skill_file: Path, fallback: str) -> str:
    text = skill_file.read_text(encoding="utf-8", errors="ignore")
    return package_name_from_skill_text(text, fallback)


def reset_leaf_dir(leaf_dir: Path, overwrite: bool) -> None:
    if not leaf_dir.exists():
        return
    if not overwrite:
        raise FileExistsError(f"generated_skills entry already exists: {leaf_dir}")
    shutil.rmtree(leaf_dir)


def copy_tree_contents(src_dir: Path, dst_dir: Path) -> None:
    dst_dir.mkdir(parents=True, exist_ok=True)
    for child in sorted(src_dir.iterdir()):
        if child.name in {".DS_Store", "__pycache__"}:
            continue
        target = dst_dir / child.name
        if child.is_dir():
            shutil.copytree(child, target, dirs_exist_ok=True, ignore=IGNORE_PATTERNS)
        else:
            shutil.copy2(child, target)


def write_leaf_metadata(leaf_dir: Path, payload: dict[str, Any]) -> None:
    leaf_dir.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    (leaf_dir / "meta.json").write_text(serialized, encoding="utf-8")


def read_leaf_metadata(leaf_dir: Path) -> dict[str, Any] | None:
    for name in ("manifest.json", "meta.json"):
        path = leaf_dir / name
        if not path.exists():
            continue
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
    return None


def _flat_package(leaf_dir: Path) -> ResolvedSkillPackage | None:
    skill_file = leaf_dir / "SKILL.md"
    if not skill_file.exists():
        return None
    fallback = sanitize_package_name(leaf_dir.name, "skill")
    package_name = package_name_from_skill_file(skill_file, fallback)
    return ResolvedSkillPackage(
        leaf_dir=leaf_dir,
        package_dir=leaf_dir,
        skill_file=skill_file,
        package_name=package_name,
        layout="flat",
    )


def _nested_package(leaf_dir: Path) -> ResolvedSkillPackage | None:
    """Compatibility fallback for older nested package layouts.

    Picks the single subdirectory containing a SKILL.md, if any.
    """
    if not leaf_dir.exists():
        return None
    candidates = [path for path in sorted(leaf_dir.iterdir()) if path.is_dir() and (path / "SKILL.md").exists()]
    if not candidates:
        return None
    if len(candidates) > 1:
        raise ValueError(f"Ambiguous generated skill packages under {leaf_dir}")
    package_dir = candidates[0]
    return ResolvedSkillPackage(
        leaf_dir=leaf_dir,
        package_dir=package_dir,
        skill_file=package_dir / "SKILL.md",
        package_name=package_dir.name,
        layout="package",
    )


def resolve_skill_package(leaf_dir: Path) -> ResolvedSkillPackage | None:
    # Canonical layout: the leaf directory itself is the mounted skill package.
    resolved = _flat_package(leaf_dir)
    if resolved is not None:
        return resolved
    # Compatibility fallback for older nested package layouts.
    return _nested_package(leaf_dir)


def has_skill_package(leaf_dir: Path) -> bool:
    return resolve_skill_package(leaf_dir) is not None


def skill_base_dir(
    task_cfg: dict[str, Any],
    skills_root: Path,
    skill_method: str,
    model_name: str | None = None,
    run_id: str | None = None,
) -> Path:
    """Resolve the generated skill package directory for a task.

    Layout priority (first existing wins):
    1. skills_root/<method>/<model>/<run_id>/<source>/<collection>/<scope>
    2. skills_root/<method>/<model>/<latest_run_id>/<source>/<collection>/<scope>
       (if run_id not specified)
    3. skills_root/<method>/<run_id>/<source>/<collection>/<scope>
       (no model layer)
    4. skills_root/<method>/<latest_run_id>/<source>/<collection>/<scope>
       (no model layer)
    5. skills_root/<method>/legacy/<model>/<source>/<collection>/<scope>
    6. skills_root/<method>/legacy/<source>/<collection>/<scope>
    7. skills_root/<method>/<model>/<source>/<collection>/<scope>
       (back-compat pre-run_id)
    8. skills_root/<method>/<source>/<collection>/<scope>
       (back-compat, no model)
    """
    scope_suffix = "shared" if task_cfg.get("skill_scope") == "shared" else f"tasks/{task_cfg['task_id']}"
    source = task_cfg["source_type"]
    collection = task_cfg["collection_slug"]
    method_root = skills_root / skill_method
    suffix = Path(source) / collection / scope_suffix

    candidates: list[Path] = []
    if model_name:
        model_root = method_root / model_name
        if run_id:
            candidates.append(model_root / run_id / suffix)
        auto_rid = latest_run_id(model_root)
        if auto_rid and not run_id:
            candidates.append(model_root / auto_rid / suffix)
    if run_id:
        candidates.append(method_root / run_id / suffix)
    auto_rid_nomodel = latest_run_id(method_root)
    if auto_rid_nomodel and not run_id:
        candidates.append(method_root / auto_rid_nomodel / suffix)

    legacy_root = method_root / "legacy"
    if model_name:
        candidates.append(legacy_root / model_name / suffix)
    candidates.append(legacy_root / suffix)
    if model_name:
        candidates.append(method_root / model_name / suffix)
    candidates.append(method_root / suffix)

    for p in candidates:
        if p.exists():
            return p
    if model_name:
        return method_root / model_name / (run_id or "(none)") / suffix
    return method_root / (run_id or "(none)") / suffix
