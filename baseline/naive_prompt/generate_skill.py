#!/usr/bin/env python3
"""Naive single-prompt baseline.

Contract:
    read:  data_source/
    write: generated_skills/naive_prompt/

For every task, makes one LLM call with the task instruction + available docs/tools
to produce a SKILL.md.  This is the simplest possible skill-generation baseline.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    import tomli as tomllib  # type: ignore[no-redef]

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "eval"))

from generated_skills_layout import get_run_id, reset_leaf_dir, write_leaf_metadata  # noqa: E402
from parallel_utils import get_thread_client, parallel_map  # noqa: E402
from runtime_config import load_api_config, load_runtime_config  # noqa: E402

# Shared strict frontmatter fixer (drops extra keys; name+description only).
_SHARED_DIR = Path(__file__).resolve().parents[1] / "_shared"
if str(_SHARED_DIR) not in sys.path:
    sys.path.insert(0, str(_SHARED_DIR))
from skill_md_helpers import fix_skill_frontmatter as _strict_fix_skill_frontmatter  # noqa: E402

METHOD_NAME = "naive_prompt"

TEXT_SUFFIXES = {
    ".md", ".mdx", ".txt", ".rst",
    ".py", ".yaml", ".yml", ".toml",
    ".csv", ".tsv", ".ini", ".cfg",
}

# ── helpers ──────────────────────────────────────────────────────────────────


def read_text_tree(root: Path, max_chars: int) -> str:
    """Read all text files under *root* into a single string, capped at *max_chars*."""
    if not root.exists():
        return ""
    parts: list[str] = []
    total = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(root)
        block = f"\n## {rel}\n{text.strip()}\n"
        if total + len(block) > max_chars:
            remain = max_chars - total
            if remain > 0:
                parts.append(block[:remain])
            break
        parts.append(block)
        total += len(block)
    return "".join(parts).strip()


def matches_repo(repo_filter: str | None, repo_name: str, repo_slug: str, collection_slug: str) -> bool:
    if not repo_filter:
        return True
    needle = repo_filter.strip().lower()
    return needle in {repo_name.lower(), repo_slug.lower(), collection_slug.lower()}


def strip_think_blocks(text: str) -> str:
    """Remove <think>...</think> reasoning blocks emitted by some models (e.g. MiniMax, kimi)."""
    import re
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def clean_skill_markdown(text: str) -> str:
    stripped = strip_think_blocks(text)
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


def ensure_frontmatter(text: str, skill_name: str, description: str) -> str:
    stripped = clean_skill_markdown(text)
    if stripped.startswith("---"):
        return stripped + "\n"
    frontmatter = (
        "---\n"
        f"name: {skill_name}\n"
        f"description: {description}\n"
        "---\n\n"
    )
    return frontmatter + stripped + "\n"


# ── task discovery ───────────────────────────────────────────────────────────


def discover_tasks(cfg, source: str, repo: str | None, task_id: str | None, select_all: bool) -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = []
    for task_json in sorted(cfg.data_source_dir.glob("*/*/tasks/*/task.json")):
        task_root = task_json.parent
        data = json.loads(task_json.read_text(encoding="utf-8"))
        task_source = str(data.get("source", "")).strip()
        if source != "all" and task_source != source:
            continue
        repo_name = str(data.get("repo_name", "")).strip()
        repo_slug = str(data.get("repo_slug", "")).strip()
        collection_slug = str(data.get("collection_slug", repo_slug)).strip()
        current_task_id = str(data.get("task_id", "")).strip()
        if task_id and current_task_id != task_id:
            continue
        if repo and not matches_repo(repo, repo_name, repo_slug, collection_slug):
            continue
        shared_root = cfg.data_source_dir / task_source / collection_slug / "shared"
        tasks.append({
            "task_id": current_task_id,
            "source": task_source,
            "repo_name": repo_name,
            "repo_slug": repo_slug,
            "collection_slug": collection_slug,
            "task_root": task_root,
            "shared_root": shared_root,
        })
    if not tasks and not select_all and not repo and not task_id:
        raise SystemExit("[ERROR] Specify --all, --repo, or --task-id.")
    if not tasks:
        target = task_id or repo or source
        raise SystemExit(f"[ERROR] No data_source tasks found for selector: {target}")
    return tasks


def discover_collections(cfg, source: str, repo: str | None) -> list[dict[str, Any]]:
    """Return one entry per unique (source, collection_slug) pair."""
    seen: set[tuple[str, str]] = set()
    collections: list[dict[str, Any]] = []
    for task_json in sorted(cfg.data_source_dir.glob("*/*/tasks/*/task.json")):
        data = json.loads(task_json.read_text(encoding="utf-8"))
        task_source = str(data.get("source", "")).strip()
        if source != "all" and task_source != source:
            continue
        repo_name = str(data.get("repo_name", "")).strip()
        repo_slug = str(data.get("repo_slug", "")).strip()
        collection_slug = str(data.get("collection_slug", repo_slug)).strip()
        if repo and not matches_repo(repo, repo_name, repo_slug, collection_slug):
            continue
        key = (task_source, collection_slug)
        if key in seen:
            continue
        seen.add(key)
        shared_root = cfg.data_source_dir / task_source / collection_slug / "shared"
        collections.append({
            "source": task_source,
            "repo_name": repo_name,
            "repo_slug": repo_slug,
            "collection_slug": collection_slug,
            "shared_root": shared_root,
        })
    if not collections:
        raise SystemExit("[ERROR] No collections found for the given source/repo filter.")
    return collections


# ── prompt ───────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """\
You are an expert at writing SKILL.md files for coding agents.

A SKILL.md is a concise reference document that will be injected into an AI coding \
agent's context before it attempts a task. The agent will see the SKILL.md alongside \
the task instruction, input files, and optionally a repository checkout.

Your goal: produce a skill document that maximizes the agent's chance of solving the \
task correctly on the first attempt.

Rules:
1. Return only Markdown. Start with YAML frontmatter containing `name` and `description`.
2. Be concrete and operational — include exact function signatures, parameter names, \
return types, output formats, and shell commands wherever the source materials provide them.
3. Organize around what the agent needs to DO, not what the library IS.
4. If helper scripts are provided, document their CLI interface precisely \
(arguments, expected inputs, outputs).
5. Anticipate common failure modes and call them out explicitly.
6. Do not fabricate details beyond what the provided materials support. \
If documentation is sparse, keep the skill short and focused.
7. Never reference hidden tests, benchmark infrastructure, or evaluation scripts.
8. Prefer actionable depth over encyclopedic breadth."""

AGNOSTIC_SYSTEM_PROMPT = """\
You are an expert at writing SKILL.md files for coding agents.

A SKILL.md is a concise reference document that will be injected into an AI coding \
agent's context before it attempts tasks related to a specific library or domain. \
The agent will see the SKILL.md alongside task instructions and input files.

Your goal: produce a general-purpose library skill document that maximizes the \
agent's chance of solving ANY task involving this library correctly.

Rules:
1. Return only Markdown. Start with YAML frontmatter containing `name` and `description`.
2. Be concrete and operational — include exact function signatures, parameter names, \
return types, output formats, and shell commands wherever the source materials provide them.
3. Organize around what the agent needs to KNOW about the library, not any specific task.
4. Cover the library's core API patterns, common workflows, and important gotchas.
5. Anticipate common failure modes and call them out explicitly.
6. Do not fabricate details beyond what the provided materials support. \
If documentation is sparse, keep the skill short and focused.
7. Never reference hidden tests, benchmark infrastructure, or evaluation scripts.
8. Prefer actionable depth over encyclopedic breadth."""


def build_user_prompt(
    task: dict[str, Any],
    max_task_docs: int,
    max_shared_docs: int,
    max_tools: int,
) -> str:
    instruction_path = task["task_root"] / "instruction.md"
    instruction = instruction_path.read_text(encoding="utf-8").strip() if instruction_path.exists() else "(no instruction)"

    task_docs = read_text_tree(task["task_root"] / "materials" / "docs", max_task_docs)
    shared_docs = read_text_tree(task["shared_root"] / "materials" / "docs", max_shared_docs)
    shared_tools = read_text_tree(task["shared_root"] / "materials" / "tools", max_tools)

    return f"""\
Generate a task-specific SKILL.md for the following coding task.

=== TASK METADATA ===
Task ID: {task['task_id']}
Source type: {task['source']}
Collection: {task['collection_slug']} ({task['repo_name']})

=== TASK INSTRUCTION ===
{instruction}

=== TASK-LEVEL DOCUMENTATION ===
{task_docs or "(none)"}

=== SHARED DOCUMENTATION (collection-level) ===
{shared_docs or "(none)"}

=== AVAILABLE HELPER SCRIPTS ===
{shared_tools or "(none)"}

Write the SKILL.md now. Include the following sections (skip any that have no \
relevant content):

1. **Overview** — What this task requires and the key library/domain involved.
2. **Quick Start** — The minimal working approach: a short code snippet or \
command sequence that gets the agent 80% of the way there.
3. **Step-by-Step Approach** — Concrete ordered steps the agent should follow \
to produce the expected output.
4. **Key APIs / Patterns** — Important functions, classes, parameters, or \
design patterns drawn from the documentation. Use exact signatures.
5. **Helper Scripts** — If scripts are available, show their usage with \
example commands.
6. **Common Pitfalls** — Specific things that are easy to get wrong \
(wrong parameter order, format mismatch, missing import, etc.).
7. **Output Requirements** — Exact expected output format, file name, \
or return value structure."""


def build_agnostic_user_prompt(
    collection: dict[str, Any],
    max_shared_docs: int,
    max_tools: int,
) -> str:
    shared_docs = read_text_tree(collection["shared_root"] / "materials" / "docs", max_shared_docs)
    shared_tools = read_text_tree(collection["shared_root"] / "materials" / "tools", max_tools)

    return f"""\
Generate a general-purpose, task-agnostic SKILL.md for the **{collection['repo_name']}** library.

This skill should help an agent solve ANY task involving this library, not a specific one.

=== LIBRARY METADATA ===
Library: {collection['collection_slug']} ({collection['repo_name']})
Source type: {collection['source']}

=== LIBRARY DOCUMENTATION ===
{shared_docs or "(none)"}

=== AVAILABLE HELPER SCRIPTS ===
{shared_tools or "(none)"}

Write the SKILL.md now. Include the following sections (skip any that have no \
relevant content):

1. **Overview** — What this library does and its core use cases.
2. **Installation & Setup** — How to install and import the library.
3. **Core API Patterns** — The most important classes, functions, and their signatures. \
Use exact signatures from the documentation.
4. **Common Workflows** — Step-by-step patterns for typical tasks with this library.
5. **Helper Scripts** — If scripts are available, show their usage with example commands.
6. **Common Pitfalls** — Specific things that are easy to get wrong \
(wrong parameter order, format mismatch, missing import, etc.).
7. **Output Conventions** — Typical output formats and file naming conventions."""


# ── LLM call ─────────────────────────────────────────────────────────────────


def llm_call(client: Any, model: str, system: str, user: str) -> tuple[str, dict[str, Any]]:
    for attempt in range(3):
        try:
            kwargs: dict[str, Any] = dict(
                model=model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=0.2,
                max_tokens=4096,
            )
            # GPT-5 reasoning models: max_tokens renamed to max_completion_tokens
            if "gpt-5" in model or "o1" in model or "o3" in model:
                del kwargs["max_tokens"]
                kwargs["max_completion_tokens"] = 16384
                kwargs["extra_body"] = {"reasoning_effort": "low"}
            try:
                resp = client.chat.completions.create(**kwargs)
            except Exception as e:
                if "temperature" in str(e).lower():
                    kwargs["temperature"] = 1
                    resp = client.chat.completions.create(**kwargs)
                else:
                    raise
            content = resp.choices[0].message.content or ""
            usage = getattr(resp, "usage", None)
            usage_dict = {
                "prompt_tokens": getattr(usage, "prompt_tokens", None) if usage else None,
                "completion_tokens": getattr(usage, "completion_tokens", None) if usage else None,
                "total_tokens": getattr(usage, "total_tokens", None) if usage else None,
            }
            return content, usage_dict
        except Exception as exc:
            print(f"    [WARN] LLM call attempt {attempt + 1} failed: {exc}")
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
    return "", {}


# ── per-task worker ──────────────────────────────────────────────────────────


def generate_one_task(
    client: Any,
    model: str,
    task: dict[str, Any],
    out_dir: Path,
    overwrite: bool,
    dry_run: bool,
    max_task_docs: int,
    max_shared_docs: int,
    max_tools: int,
) -> bool:
    if out_dir.exists() and not overwrite:
        print(f"[skip] {out_dir} exists")
        return True

    label = f"{task['source']}:{task['collection_slug']}:{task['task_id']}"
    user_prompt = build_user_prompt(task, max_task_docs, max_shared_docs, max_tools)

    if dry_run:
        print(f"[DRY-RUN] {label} -> {out_dir}")
        return True

    print(f"[run] {label}")
    _start = time.time()
    raw, usage = llm_call(client, model, SYSTEM_PROMPT, user_prompt)
    if not raw:
        print(f"[fail] empty response for {label}")
        return False

    skill_md = ensure_frontmatter(
        raw,
        f"{task['task_id']}-{METHOD_NAME}",
        f"Task-specific skill for {task['task_id']}.",
    )
    # Strip any foreign top-level keys (version/tags/id/...) the model may emit.
    skill_md = _strict_fix_skill_frontmatter(skill_md, task["task_id"], task["repo_name"])

    reset_leaf_dir(out_dir, overwrite=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")
    write_leaf_metadata(out_dir, {
        "method": METHOD_NAME,
        "source": task["source"],
        "repo_name": task["repo_name"],
        "repo_slug": task["repo_slug"],
        "collection_slug": task["collection_slug"],
        "task_id": task["task_id"],
        "scope": "task",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "model": model,
        "usage": usage,
        "duration_seconds": round(time.time() - _start, 2),
    })
    print(f"[ok] {label} -> {out_dir}")
    return True


# ── per-collection worker (agnostic scope) ──────────────────────────────────


def generate_one_collection(
    client: Any,
    model: str,
    collection: dict[str, Any],
    out_dir: Path,
    overwrite: bool,
    dry_run: bool,
    max_shared_docs: int,
    max_tools: int,
) -> bool:
    if out_dir.exists() and not overwrite:
        print(f"[skip] {out_dir} exists")
        return True

    label = f"{collection['source']}:{collection['collection_slug']}:agnostic"
    user_prompt = build_agnostic_user_prompt(collection, max_shared_docs, max_tools)

    if dry_run:
        print(f"[DRY-RUN] {label} -> {out_dir}")
        return True

    print(f"[run] {label}")
    _start = time.time()
    raw, usage = llm_call(client, model, AGNOSTIC_SYSTEM_PROMPT, user_prompt)
    if not raw:
        print(f"[fail] empty response for {label}")
        return False

    skill_md = ensure_frontmatter(
        raw,
        f"{collection['collection_slug']}-library",
        f"General-purpose skill for the {collection['repo_name']} library.",
    )
    skill_md = _strict_fix_skill_frontmatter(skill_md, collection["collection_slug"], collection["repo_name"])

    reset_leaf_dir(out_dir, overwrite=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")
    write_leaf_metadata(out_dir, {
        "method": METHOD_NAME,
        "source": collection["source"],
        "repo_name": collection["repo_name"],
        "repo_slug": collection["repo_slug"],
        "collection_slug": collection["collection_slug"],
        "task_id": "agnostic",
        "scope": "agnostic",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "model": model,
        "usage": usage,
        "duration_seconds": round(time.time() - _start, 2),
    })
    print(f"[ok] {label} -> {out_dir}")
    return True


# ── main ─────────────────────────────────────────────────────────────────────


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate naive single-prompt skills from data_source")
    parser.add_argument("--source", choices=["code_repo", "code_doc", "domain_knowledge_doc", "all"], default="all")
    parser.add_argument("--repo", help="Filter by repo_name, repo_slug, or collection_slug")
    parser.add_argument("--task-id", help="Generate for one task id")
    parser.add_argument("--all", action="store_true", help="Generate for all matching tasks")
    parser.add_argument("--scope", choices=["task", "agnostic"], default="task",
                        help="'task' = one SKILL.md per task (default); 'agnostic' = one per collection")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing output")
    parser.add_argument("--dry-run", action="store_true", help="Print targets without generating")
    parser.add_argument("--config", help="Path to runtime config yaml")
    parser.add_argument("--max-parallel", type=int, default=20, help="Max parallel LLM calls")
    parser.add_argument("--max-task-docs", type=int, default=12000, help="Max chars for task-level docs")
    parser.add_argument("--max-shared-docs", type=int, default=8000, help="Max chars for shared docs")
    parser.add_argument("--max-tools", type=int, default=6000, help="Max chars for helper scripts")
    parser.add_argument("--model-name", help="Model name for output directory (default: from API config)")
    parser.add_argument("--run-id", help="Run id subdirectory under model (default: REPO2SKILL_RUN_ID env or auto-generated timestamp YYYYMMDD-HHMMSS)")
    args = parser.parse_args()
    run_id = get_run_id(args.run_id)
    cfg = load_runtime_config(args.config)

    if args.scope == "agnostic":
        collections = discover_collections(cfg, args.source, args.repo)
        print(f"Method:      {METHOD_NAME} (agnostic)")
        print(f"Collections: {len(collections)}")
        if args.dry_run:
            print("[DRY RUN]")

        client = None
        model = "dry-run"
        api_cfg: dict[str, str] | None = None
        model_name = args.model_name or ""
        if not args.dry_run:
            api_cfg = load_api_config(cfg)
            model = api_cfg["model"]
            if not model_name:
                model_name = model
            if args.max_parallel <= 1:
                from openai import OpenAI
                client = OpenAI(api_key=api_cfg["api_key"], base_url=api_cfg["base_url"])

        def _worker(col: dict[str, Any]) -> bool:
            local_client = client
            if not args.dry_run and api_cfg is not None:
                local_client = client or get_thread_client(api_cfg)
            if model_name:
                out_dir = (
                    cfg.generated_skills_dir / METHOD_NAME / model_name / run_id
                    / col["source"] / col["collection_slug"] / "agnostic"
                )
            else:
                out_dir = (
                    cfg.generated_skills_dir / METHOD_NAME / run_id
                    / col["source"] / col["collection_slug"] / "agnostic"
                )
            return generate_one_collection(
                client=local_client, model=model, collection=col,
                out_dir=out_dir, overwrite=args.overwrite, dry_run=args.dry_run,
                max_shared_docs=args.max_shared_docs, max_tools=args.max_tools,
            )

        if args.max_parallel <= 1:
            results = [_worker(c) for c in collections]
        else:
            results = parallel_map(collections, _worker, args.max_parallel)

        success = sum(1 for r in results if r)
        print(f"\n[SUMMARY] success={success} total={len(collections)}")
        return 0 if success == len(collections) else 1

    # ── scope == "task" (default, original behavior) ────────────────────────
    tasks = discover_tasks(cfg, args.source, args.repo, args.task_id, args.all)

    print(f"Method:  {METHOD_NAME}")
    print(f"Tasks:   {len(tasks)}")
    if args.dry_run:
        print("[DRY RUN]")

    client = None
    model = "dry-run"
    api_cfg: dict[str, str] | None = None
    model_name = args.model_name or ""
    if not args.dry_run:
        api_cfg = load_api_config(cfg)
        model = api_cfg["model"]
        if not model_name:
            model_name = model
        if args.max_parallel <= 1:
            from openai import OpenAI
            client = OpenAI(api_key=api_cfg["api_key"], base_url=api_cfg["base_url"])

    def _task_worker(task: dict[str, Any]) -> bool:
        local_client = client
        if not args.dry_run and api_cfg is not None:
            local_client = client or get_thread_client(api_cfg)
        if model_name:
            out_dir = (
                cfg.generated_skills_dir / METHOD_NAME / model_name / run_id
                / task["source"] / task["collection_slug"]
                / "tasks" / task["task_id"]
            )
        else:
            out_dir = (
                cfg.generated_skills_dir / METHOD_NAME / run_id
                / task["source"] / task["collection_slug"]
                / "tasks" / task["task_id"]
            )
        return generate_one_task(
            client=local_client,
            model=model,
            task=task,
            out_dir=out_dir,
            overwrite=args.overwrite,
            dry_run=args.dry_run,
            max_task_docs=args.max_task_docs,
            max_shared_docs=args.max_shared_docs,
            max_tools=args.max_tools,
        )

    if args.max_parallel <= 1:
        results = [_task_worker(t) for t in tasks]
    else:
        results = parallel_map(tasks, _task_worker, args.max_parallel)

    success = sum(1 for r in results if r)
    print(f"\n[SUMMARY] success={success} total={len(tasks)}")
    return 0 if success == len(tasks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
