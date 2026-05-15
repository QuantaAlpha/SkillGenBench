#!/usr/bin/env python3
"""Claude Code CLI / CCR runner for skill_evaluation benchmarks.

Replaces the old OpenAI API + prompt-embedding approach with a long-lived
Docker container running Claude Code CLI with native Skill tool support.
"""

from __future__ import annotations

import base64
import json
import re
import shutil
import subprocess
import time
import traceback
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from eval_shared import (
    TrajectoryBuilder,
    source_label,
    write_trial_json,
)
from generated_skills_layout import copy_tree_contents, resolve_skill_package, skill_base_dir
try:
    from openai_strip_proxy import ensure_strip_proxy_running
except ImportError:
    ensure_strip_proxy_running = None  # optional: only needed for models emitting reasoning_content
from skill_method_profiles import stages_skill


# ---------------------------------------------------------------------------
# Container paths (must match run_eval.py constants)
# ---------------------------------------------------------------------------
CONTAINER_ROOT = "/workspace"
CONTAINER_INPUT = "/workspace/input"
CONTAINER_OUTPUT = "/workspace/output"
CONTAINER_DOCS = "/workspace/docs"
CONTAINER_SKILL = "/workspace/skill"
CONTAINER_REFERENCE_REPO = "/workspace/reference_repo"
CONTAINER_GROUNDTRUTH = "/workspace/data/groundtruth"
CONTAINER_AGENT_OUTPUT = "/workspace/agent_output.py"

CLAUDE_TOOLS_WITH_SKILL = "Bash,Edit,Write,Read,Glob,Grep,Skill"
CLAUDE_TOOLS_WITHOUT_SKILL = "Bash,Edit,Write,Read,Glob,Grep"
SKILLSBENCH_GENERATE_SKILLS_FIRST_BLOCK = """
## Important: Generate Skills First

Before attempting to solve this task, please follow these steps:

1. **Analyze the task requirements** and identify what domain knowledge, APIs, or techniques are needed.
2. **Write 1-5 modular skill documents** that would help solve this task. Each skill should:
   - Focus on a specific tool, library, API, or technique
   - Include installation/setup instructions if applicable
   - Provide code examples and usage patterns
   - Be reusable for similar tasks
3. **Save each skill** as a markdown file in the `environment/skills/` directory with a descriptive name (e.g., `pandas-dataframe.md`, `opencv-image-processing.md`).
4. **Then solve the task** using the skills you created as reference.

This approach tests your ability to identify and document relevant knowledge before applying it.
""".strip()


@dataclass(frozen=True)
class StagedSkillMounts:
    skill_staging_dir: Path
    workspace_skill_dir: Path
    resolved_skill_dir: Path
    skill_file: Path
    package_name: str
    layout: str


def claude_docker_image_name(profile: str) -> str:
    """Map docker_image profile to Claude-enabled image name."""
    if profile == "heavy":
        return "gittaskbench-claude-heavy:v1"
    return "gittaskbench-claude-light:v1"


def prepare_ccr_config(api_env: dict[str, str], staging_root: Path) -> Path | None:
    """Materialize a ccr config directory to mount into the container."""
    if api_env.get("CLAUDE_AGENT_CLI", "claude") != "ccr":
        return None

    provider_name = api_env["CCR_PROVIDER_NAME"]
    model = api_env["CCR_MODEL"]
    router_dir = staging_root / "_ccr_router"
    router_dir.mkdir(parents=True, exist_ok=True)
    (router_dir / "logs").mkdir(parents=True, exist_ok=True)

    transformer_use = [t.strip() for t in api_env["CCR_TRANSFORMER"].split(",") if t.strip()]
    transformer_opts: dict = {}

    backend_url = api_env["CCR_API_BASE_URL"]
    backend_key = api_env["CCR_API_KEY"]

    if "openai" in transformer_use and ensure_strip_proxy_running is not None:
        # Route through local strip proxy so reasoning_content is stripped
        # before CCR converts it to a thinking block (which causes 400 errors
        # on subsequent turns when kimi-k2.5 sees thinking "enabled" but the
        # next assistant message lacks reasoning_content).
        backend_url = ensure_strip_proxy_running(backend_url, backend_key)

    config = {
        "LOG": True,
        "LOG_LEVEL": "debug",
        "API_TIMEOUT_MS": 600000,
        "Providers": [
            {
                "name": provider_name,
                "api_base_url": backend_url,
                "api_key": backend_key,
                "models": [model],
                "transformer": {"use": transformer_use, **transformer_opts},
            }
        ],
        "Router": {
            "default": f"{provider_name},{model}",
            "background": f"{provider_name},{model}",
            "think": f"{provider_name},{model}",
            "longContext": f"{provider_name},{model}",
            "webSearch": f"{provider_name},{model}",
        },
    }
    (router_dir / "config.json").write_text(
        json.dumps(config, ensure_ascii=True, indent=2),
        encoding="utf-8",
    )
    return router_dir


def prepare_skill_for_claude(
    task_cfg: dict[str, Any],
    skills_root: Path,
    skill_method: str,
    staging_dir: Path,
    model_name: str | None = None,
    run_id: str | None = None,
) -> StagedSkillMounts | None:
    """Stage the selected skill package into Claude's skills layout.

    Returns metadata for:
    - the root directory to mount at /root/.claude/skills
    - the selected package directory to mirror at /workspace/skill
    Returns None if this method does not stage a skill, or if no skill package
    is available for the task.
    """
    if not stages_skill(skill_method):
        return None

    base = skill_base_dir(task_cfg, skills_root, skill_method, model_name, run_id)
    resolved = resolve_skill_package(base)
    if resolved is None:
        return None

    dest_dir = staging_dir / resolved.package_name
    if resolved.layout == "flat":
        copy_tree_contents(resolved.package_dir, dest_dir)
    else:
        shutil.copytree(
            resolved.package_dir,
            dest_dir,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns(".DS_Store", "__pycache__"),
        )

    if resolved.skill_file.name != "SKILL.md":
        (dest_dir / "SKILL.md").write_text(
            resolved.skill_file.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        staged_variant_file = dest_dir / resolved.skill_file.name
        if staged_variant_file.exists():
            staged_variant_file.unlink()

    return StagedSkillMounts(
        skill_staging_dir=staging_dir,
        workspace_skill_dir=dest_dir,
        resolved_skill_dir=resolved.package_dir,
        skill_file=resolved.skill_file,
        package_name=resolved.package_name,
        layout=resolved.layout,
    )


def build_claude_prompt(task_cfg: dict[str, Any], skill_staged: bool) -> str:
    """Build a concise task prompt for claude -p.

    Unlike the old runner, we do NOT embed skill text or docs here.
    Claude Code reads files and uses the Skill tool natively.
    """
    submission_kind = task_cfg.get("submission_kind", "script")
    expected_output = task_cfg.get("expected_output_file", "")

    sections = [
        "Read /workspace/instruction.md for the full task description.",
        f"Input files are at {CONTAINER_INPUT}/.",
        f"Documentation is at {CONTAINER_DOCS}/.",
    ]

    if submission_kind == "agent_output":
        sections.append(
            f"Write the complete Python solution to {CONTAINER_AGENT_OUTPUT}. "
            "The file must be importable and define any required functions (e.g. solve())."
        )
    else:
        output_file = expected_output or "output.txt"
        sections.append(
            f"Write the final output artifact to {CONTAINER_OUTPUT}/{output_file}. "
            f"Use {CONTAINER_OUTPUT}/cache/ for temporary downloads if needed."
        )

    if task_cfg.get("needs_reference_repo"):
        sections.append(
            f"A reference repository is available at {CONTAINER_REFERENCE_REPO}/."
        )

    if skill_staged:
        sections.append(
            "IMPORTANT: You MUST use the Skill tool at least once before implementing "
            "to load and follow the most relevant skill guidance."
        )
        sections.append(
            f"If the triggered skill references bundled helper files such as scripts/ or references/, "
            f"use the mirrored skill package under {CONTAINER_SKILL}/."
        )

    return "\n".join(sections)


def maybe_append_skillsbench_instruction(
    instruction_text: str,
    skill_method: str,
) -> str:
    """Append SkillsBench guidance into instruction.md when using skillsbench_generate."""
    if skill_method != "skillsbench_generate":
        return instruction_text
    if "## Important: Generate Skills First" in instruction_text:
        return instruction_text
    return f"{instruction_text.rstrip()}\n\n{SKILLSBENCH_GENERATE_SKILLS_FIRST_BLOCK}\n"


def maybe_export_skillsbench_generated_skills(
    task_cfg: dict[str, Any],
    skill_method: str,
    trial_num: int,
    trial_dir: Path,
    skills_root: Path,
) -> dict[str, Any] | None:
    """Export runtime-generated skills from trial workspace for inspection/reuse."""
    if skill_method != "skillsbench_generate":
        return None

    runtime_skills_dir = trial_dir / "environment" / "skills"
    if not runtime_skills_dir.exists():
        return None

    source = str(task_cfg.get("source_type", "")).strip()
    collection = str(task_cfg.get("collection_slug", "")).strip()
    task_id = str(task_cfg.get("task_id", "")).strip()
    if not source or not collection or not task_id:
        return None

    export_dir = (
        skills_root
        / skill_method
        / source
        / collection
        / "tasks"
        / task_id
        / "agent_generated"
        / f"trial_{trial_num:03d}"
    )
    export_dir.mkdir(parents=True, exist_ok=True)
    copy_tree_contents(runtime_skills_dir, export_dir)

    files = [str(p.relative_to(export_dir)) for p in sorted(export_dir.rglob("*")) if p.is_file()]
    meta = {
        "exported_from": str(runtime_skills_dir),
        "exported_to": str(export_dir),
        "file_count": len(files),
        "files": files,
    }
    (export_dir / "_export_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return meta


def _container_name(task_id: str, trial_num: int) -> str:
    """Generate a unique container name for parallel safety.

    Combines microsecond timestamp + PID so concurrent runs of different
    skill methods on the same task_id don't collide on the seconds field.
    """
    import os as _os
    ts_us = int(time.time() * 1_000_000)
    pid = _os.getpid()
    # Docker container names: only [a-zA-Z0-9_.-] allowed
    safe_id = re.sub(r"[^a-zA-Z0-9_.-]", "-", task_id)
    return f"r2s-claude-{safe_id}-t{trial_num}-{ts_us}-{pid}"


def start_eval_container(
    task_cfg: dict[str, Any],
    trial_dir: Path,
    container_name: str,
    repos_dir: Path,
    api_env: dict[str, str] | None = None,
    skill_staging_dir: Path | None = None,
    workspace_skill_dir: Path | None = None,
    ccr_config_dir: Path | None = None,
) -> str:
    """Start a long-lived Docker container for a trial.

    Used by both the Claude runner (which mounts skill + api_env + optional
    ccr config) and the noskill runner (which only needs the base mounts
    to run ``test.sh``). Returns the container ID.
    """
    api_env = api_env or {}
    logs_dir = trial_dir / "logs" / "verifier"
    logs_dir.mkdir(parents=True, exist_ok=True)

    import os as _os
    docker_proxy = _os.environ.get("EVAL_DOCKER_PROXY", "")

    cmd = [
        "docker", "run", "-d",
        "--name", container_name,
    ]
    cmd += [
        "-v", f"{trial_dir}:{CONTAINER_ROOT}",
        "-v", f"{task_cfg['context_input_dir']}:{CONTAINER_INPUT}:ro",
        "-v", f"{task_cfg['context_docs_dir']}:{CONTAINER_DOCS}:ro",
        "-v", f"{task_cfg['tests_dir']}:{CONTAINER_ROOT}/tests:ro",
        "-v", f"{logs_dir}:/logs/verifier",
        "-w", CONTAINER_ROOT,
        "-e", f"INPUT_DIR={CONTAINER_INPUT}",
        "-e", f"OUTPUT_DIR={CONTAINER_OUTPUT}",
        "-e", f"DOCS_DIR={CONTAINER_DOCS}",
        "-e", f"SKILL_DIR={CONTAINER_SKILL}",
        "-e", f"REFERENCE_REPO_DIR={CONTAINER_REFERENCE_REPO}",
        "-e", "TEST_ROOT_DIR=/workspace",
    ]

    groundtruth_dir = task_cfg.get("context_groundtruth_dir")
    if groundtruth_dir:
        groundtruth_path = Path(groundtruth_dir)
        if groundtruth_path.exists():
            cmd += ["-v", f"{groundtruth_path}:{CONTAINER_GROUNDTRUTH}:ro"]

    # Proxy configuration for container API calls
    if docker_proxy:
        cmd += [
            "-e", f"http_proxy={docker_proxy}",
            "-e", f"https_proxy={docker_proxy}",
            "-e", f"HTTP_PROXY={docker_proxy}",
            "-e", f"HTTPS_PROXY={docker_proxy}",
            "-e", "no_proxy=127.0.0.1,localhost",
            "-e", "NO_PROXY=127.0.0.1,localhost",
        ]
    else:
        cmd += [
            "-e", "http_proxy=",
            "-e", "https_proxy=",
            "-e", "HTTP_PROXY=",
            "-e", "HTTPS_PROXY=",
            "-e", "no_proxy=*",
            "-e", "NO_PROXY=*",
        ]

    # Pass API key
    for key, value in api_env.items():
        cmd += ["-e", f"{key}={value}"]

    # Mount skills if applicable
    if skill_staging_dir is not None:
        cmd += ["-v", f"{skill_staging_dir}:/root/.claude/skills:ro"]
    if workspace_skill_dir is not None:
        cmd += ["-v", f"{workspace_skill_dir}:{CONTAINER_SKILL}:ro"]
    if ccr_config_dir is not None:
        cmd += ["-v", f"{ccr_config_dir}:/root/.claude-code-router"]

    # Mount reference repo if needed
    if task_cfg.get("needs_reference_repo"):
        repo_name = task_cfg.get("reference_repo_name")
        repo_path = repos_dir / repo_name
        if not repo_path.exists():
            raise FileNotFoundError(f"Reference repo not found: {repo_path}")
        cmd += ["-v", f"{repo_path}:{CONTAINER_REFERENCE_REPO}:ro"]

    # Image name
    cmd.append(claude_docker_image_name(task_cfg.get("docker_image", "light")))
    cmd += ["sleep", "infinity"]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to start container: {result.stderr.strip()}")

    container_id = result.stdout.strip()
    return container_id


def exec_claude_agent(
    container_id: str,
    trial_dir: Path,
    prompt: str,
    skill_staged: bool,
    timeout_sec: int = 600,
) -> tuple[int, str, str]:
    """Execute Claude Code CLI inside the container.

    The prompt is base64-encoded to avoid shell escaping issues.
    """
    prompt_b64 = base64.b64encode(prompt.encode("utf-8")).decode("ascii")

    allowed_tools = CLAUDE_TOOLS_WITH_SKILL if skill_staged else CLAUDE_TOOLS_WITHOUT_SKILL

    # Write prompt to file inside container, then invoke claude/ccr.
    # When using CCR mode with an OpenAI-compatible backend, we start
    # anthropic_proxy.py inside the container to translate Anthropic→OpenAI
    # format (which strips incompatible params like 'reasoning').
    shell_script = (
        "set -o pipefail && "
        f'PROMPT_B64="{prompt_b64}" && '
        'printf "%s" "$PROMPT_B64" | base64 -d > /root/.task_instruction.txt && '
        'if [ "${CLAUDE_AGENT_CLI:-claude}" = "ccr" ] && [ -f /workspace/anthropic_proxy.py ]; then '
        '  _raw_url="${CCR_API_BASE_URL:-}" ; '
        '  export BACKEND_URL="${_raw_url%%/chat/completions*}" ; '
        '  export BACKEND_KEY="${CCR_API_KEY:-}" ; '
        '  export BACKEND_MODEL="${CCR_MODEL:-gpt-5-2025-08-07}" ; '
        '  export PROXY_PORT=4000 ; '
        '  python3 /workspace/anthropic_proxy.py &>/tmp/proxy.log & '
        '  PROXY_PID=$! ; '
        '  sleep 2 ; '
        '  if ! kill -0 $PROXY_PID 2>/dev/null; then echo "PROXY FAILED TO START" && cat /tmp/proxy.log; fi ; '
        '  export ANTHROPIC_BASE_URL="http://127.0.0.1:4000" ; '
        '  export ANTHROPIC_API_KEY="dummy-for-proxy" ; '
        '  unset CCR_API_BASE_URL CCR_API_KEY CCR_MODEL CCR_PROVIDER_NAME CCR_TRANSFORMER CLAUDE_AGENT_CLI ; '
        '  agent_prefix="claude"; '
        '  set -- --model "claude-sonnet-4-5-20250514"; '
        'elif [ "${CLAUDE_AGENT_CLI:-claude}" = "ccr" ]; then '
        '  if ! command -v ccr >/dev/null 2>&1; then '
        '    echo "ccr is not installed in the container" | tee /workspace/claude_output.jsonl ; '
        '    printf "%s" "127" > /workspace/claude_agent_rc.txt ; '
        '    exit 0 ; '
        '  fi; '
        '  agent_prefix="ccr code"; '
        '  set --; '
        'else '
        '  if ! command -v claude >/dev/null 2>&1; then '
        '    echo "claude is not installed in the container" | tee /workspace/claude_output.jsonl ; '
        '    printf "%s" "127" > /workspace/claude_agent_rc.txt ; '
        '    exit 0 ; '
        '  fi; '
        '  agent_prefix="claude"; '
        '  if [ -n "${ANTHROPIC_MODEL:-}" ]; then set -- --model "$ANTHROPIC_MODEL"; else set --; fi; '
        'fi && '
        '$agent_prefix --verbose --output-format stream-json '
        '"$@" '
        '-p "$(cat /root/.task_instruction.txt)" '
        f'--allowedTools "{allowed_tools}" '
        '2>&1 </dev/null | tee /workspace/claude_output.jsonl ; '
        'agent_rc=${PIPESTATUS[0]} ; '
        'printf "%s" "$agent_rc" > /workspace/claude_agent_rc.txt ; '
        'exit 0'
    )

    cmd = ["docker", "exec", container_id, "bash", "-c", shell_script]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec)
        agent_rc_path = trial_dir / "claude_agent_rc.txt"
        agent_rc = result.returncode
        if result.returncode == 0 and agent_rc_path.exists():
            try:
                agent_rc = int(agent_rc_path.read_text(encoding="utf-8").strip())
            except ValueError:
                agent_rc = result.returncode
        return agent_rc, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", f"Claude agent timeout after {timeout_sec}s"
    except Exception as exc:
        return -1, "", f"Claude agent error: {exc}"


def exec_test_runner(
    container_id: str,
    timeout_sec: int = 180,
) -> tuple[int, str, str]:
    """Run test.sh inside the container."""
    cmd = ["docker", "exec", container_id, "bash", "/workspace/tests/test.sh"]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec)
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", f"Test runner timeout after {timeout_sec}s"
    except Exception as exc:
        return -1, "", f"Test runner error: {exc}"


def cleanup_container(container_name: str) -> None:
    """Remove a container, ignoring errors if it's already gone."""
    subprocess.run(
        ["docker", "rm", "-f", container_name],
        capture_output=True, timeout=30,
    )


def cleanup_orphaned_containers() -> None:
    """Remove any leftover r2s-* trial containers from previous runs.

    Catches both ``r2s-claude-*`` (claude runner) and ``r2s-noskill-*``
    (direct LLM runner) container names.
    """
    try:
        result = subprocess.run(
            ["docker", "ps", "-a", "--filter", "name=r2s-", "--format", "{{.Names}}"],
            capture_output=True, text=True, timeout=30,
        )
    except FileNotFoundError:
        return
    if result.returncode == 0 and result.stdout.strip():
        names = [
            name for name in result.stdout.strip().splitlines()
            if name.startswith("r2s-claude-") or name.startswith("r2s-noskill-")
        ]
        for name in names:
            subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=30)
        if names:
            print(f"  Cleaned up {len(names)} orphaned container(s)")


def _extract_text(obj: Any) -> str:
    """Recursively extract all text content from a JSON object."""
    if isinstance(obj, str):
        return obj
    if isinstance(obj, list):
        return " ".join(_extract_text(v) for v in obj)
    if isinstance(obj, dict):
        return " ".join(_extract_text(v) for v in obj.values())
    return ""


def _estimate_tokens_from_events(events: list[dict[str, Any]]) -> tuple[int, int]:
    """Estimate input/output tokens from stream-json events when usage is unavailable.

    Uses ~4 chars/token approximation. Input = user/system messages;
    output = assistant message content blocks.
    Returns (estimated_input_tokens, estimated_output_tokens).
    """
    input_chars = 0
    output_chars = 0
    for event in events:
        etype = event.get("type")
        msg = event.get("message", {})
        if not isinstance(msg, dict):
            msg = {}

        if etype == "assistant":
            content = msg.get("content", [])
            if isinstance(content, list):
                for block in content:
                    if isinstance(block, dict):
                        btype = block.get("type", "")
                        if btype == "text":
                            output_chars += len(block.get("text", ""))
                        elif btype == "tool_use":
                            output_chars += len(json.dumps(block.get("input", {})))
            elif isinstance(content, str):
                output_chars += len(content)
        elif etype == "user":
            tool_result = event.get("tool_use_result", {})
            if isinstance(tool_result, dict):
                input_chars += len(tool_result.get("stdout", ""))
                input_chars += len(tool_result.get("stderr", ""))
            content = msg.get("content", [])
            input_chars += len(_extract_text(content))
        elif etype == "system":
            input_chars += len(_extract_text(msg))
        elif etype == "result":
            output_chars += len(event.get("result", ""))

    CHARS_PER_TOKEN = 4
    return input_chars // CHARS_PER_TOKEN, output_chars // CHARS_PER_TOKEN


def parse_claude_log(log_path: Path) -> dict[str, Any]:
    """Parse claude --output-format stream-json output for metadata.

    Returns dict with skill_triggered, tool_usage, token counts, agent_turns.
    When the backend (e.g. CCR) reports zero tokens, falls back to a character-
    length estimate (~4 chars/token) and sets token_source='estimated'.
    """
    info: dict[str, Any] = {
        "skill_triggered": False,
        "tool_usage": {},
        "total_input_tokens": 0,
        "total_output_tokens": 0,
        "agent_turns": 0,
        "usage_seen": False,
        "token_source": "none",
    }
    if not log_path.exists():
        return info

    events: list[dict[str, Any]] = []
    text = log_path.read_text(encoding="utf-8", errors="ignore")
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        events.append(event)

        # Count tool usage from content blocks
        msg = event.get("message", {})
        if isinstance(msg, dict):
            content = msg.get("content", [])
            if isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        tool_name = block.get("name", "unknown")
                        info["tool_usage"][tool_name] = info["tool_usage"].get(tool_name, 0) + 1
                        if tool_name == "Skill":
                            info["skill_triggered"] = True

        # Token usage from usage field
        usage = event.get("usage", {})
        if isinstance(usage, dict):
            inp = usage.get("input_tokens", 0)
            out = usage.get("output_tokens", 0)
            if isinstance(inp, (int, float)):
                info["usage_seen"] = True
                info["total_input_tokens"] += int(inp)
            if isinstance(out, (int, float)):
                info["usage_seen"] = True
                info["total_output_tokens"] += int(out)

        # Count agent turns (assistant messages)
        if event.get("type") == "assistant" or (isinstance(msg, dict) and msg.get("role") == "assistant"):
            info["agent_turns"] += 1

    if info["usage_seen"] and (info["total_input_tokens"] > 0 or info["total_output_tokens"] > 0):
        info["token_source"] = "reported"
    elif events:
        # CCR and other proxies may report usage as all zeros — fall back to estimation
        est_in, est_out = _estimate_tokens_from_events(events)
        info["total_input_tokens"] = est_in
        info["total_output_tokens"] = est_out
        info["usage_seen"] = True
        info["token_source"] = "estimated"

    return info


def collect_validation_results(trial_dir: Path) -> dict[str, Any]:
    """Parse validation artifacts from trial_dir/logs/verifier/.

    Same logic as run_eval.validate_trial() but without docker exec.
    """
    logs_dir = trial_dir / "logs" / "verifier"
    result: dict[str, Any] = {
        "validation_level": 2,
        "passed": False,
        "reward": 0.0,
        "test_summary": None,
        "ctrf_path": None,
        "errors": [],
    }

    ctrf_file = logs_dir / "ctrf.json"
    reward_file = logs_dir / "reward.txt"

    if ctrf_file.exists():
        try:
            ctrf_data = json.loads(ctrf_file.read_text(encoding="utf-8"))
            summary = (ctrf_data.get("results") or {}).get("summary") or {}
            result["test_summary"] = summary
            result["ctrf_path"] = str(ctrf_file)
            total = int(summary.get("tests", 0) or 0)
            failed = int(summary.get("failed", 0) or 0)
            result["passed"] = total > 0 and failed == 0
        except Exception as exc:
            result["errors"].append(f"Invalid ctrf.json: {exc}")
    else:
        result["errors"].append("ctrf.json not generated")

    if reward_file.exists():
        try:
            reward = float(reward_file.read_text(encoding="utf-8").strip())
            result["reward"] = reward if 0.0 <= reward <= 1.0 else 0.0
            if not 0.0 <= reward <= 1.0:
                result["errors"].append(f"Invalid reward value: {reward}")
        except Exception as exc:
            result["errors"].append(f"Cannot parse reward.txt: {exc}")
    else:
        result["errors"].append("reward.txt not generated")

    if not result["errors"] and result["reward"] >= 1.0:
        result["passed"] = True

    return result


def run_claude_trial(
    task_cfg: dict[str, Any],
    trial_num: int,
    skill_method: str,
    skills_root: Path,
    results_dir: Path,
    repos_dir: Path,
    api_env: dict[str, str],
    dry_run: bool = False,
    timeout_sec: int = 600,
    model_name: str | None = None,
    run_id: str | None = None,
) -> dict[str, Any]:
    """Run a single trial using Claude Code CLI inside Docker.

    This replaces the old run_trial() that used OpenAI API + code extraction.
    """
    task_id = task_cfg["task_id"]
    agent_cli = api_env.get("CLAUDE_AGENT_CLI", "claude")
    trial_dir = results_dir / task_id / f"trial_{trial_num:03d}"
    trial_dir.mkdir(parents=True, exist_ok=True)
    (trial_dir / "output").mkdir(exist_ok=True)

    tb = TrajectoryBuilder(task_id, trial_num, "claude-code")

    record: dict[str, Any] = {
        "task_id": task_id,
        "source_type": task_cfg.get("source_type"),
        "repo_name": task_cfg.get("repo_name"),
        "source": source_label(task_cfg.get("source_type"), task_cfg.get("repo_name")),
        "skill_method": skill_method,
        "trial": trial_num,
        "timestamp": datetime.now().isoformat(),
        "runner": "claude",
        "agent_cli": agent_cli,
        "validation_level": 0,
        "reward": 0.0,
        "validation_errors": [],
        "test_summary": None,
        "ctrf_path": None,
        "pass": False,
        "skill_triggered": False,
        "tool_usage": {},
        "agent_turns": 0,
        "claude_input_tokens": None,
        "claude_output_tokens": None,
        "claude_agent_rc": None,
        "llm_latency_ms": None,
        "token_source": "none",
        "prompt_tokens": None,
        "completion_tokens": None,
        "total_tokens": None,
    }

    # Copy instruction.md into trial_dir so it's visible at /workspace/instruction.md
    instruction_src = task_cfg["instruction_path"]
    instruction_dst = trial_dir / "instruction.md"
    if instruction_src.exists():
        instruction_text = instruction_src.read_text(encoding="utf-8")
        instruction_text = maybe_append_skillsbench_instruction(
            instruction_text=instruction_text,
            skill_method=skill_method,
        )
        instruction_dst.write_text(instruction_text, encoding="utf-8")

    # Prepare skill staging
    skill_staging = trial_dir / "_skill_staging"
    skill_staging.mkdir(parents=True, exist_ok=True)
    staged_skill_mounts = prepare_skill_for_claude(
        task_cfg,
        skills_root,
        skill_method,
        skill_staging,
        model_name=model_name,
        run_id=run_id,
    )
    skill_staging_dir = staged_skill_mounts.skill_staging_dir if staged_skill_mounts else None
    workspace_skill_dir = staged_skill_mounts.workspace_skill_dir if staged_skill_mounts else None
    skill_staged = staged_skill_mounts is not None
    expected_skill_dir = skill_base_dir(task_cfg, skills_root, skill_method, model_name, run_id)
    skill_staging_meta = {
        "task_id": task_id,
        "skill_method": skill_method,
        "skill_staged": skill_staged,
        "requested_model_name": model_name,
        "requested_run_id": run_id,
        "expected_skill_dir": str(expected_skill_dir),
        "container_skills_mount": "/root/.claude/skills",
        "container_workspace_skill": CONTAINER_SKILL,
    }
    if staged_skill_mounts is not None:
        skill_staging_meta.update(
            {
                "resolved_skill_dir": str(staged_skill_mounts.resolved_skill_dir),
                "resolved_skill_file": str(staged_skill_mounts.skill_file),
                "staging_root": str(staged_skill_mounts.skill_staging_dir),
                "workspace_skill_dir": str(staged_skill_mounts.workspace_skill_dir),
                "package_name": staged_skill_mounts.package_name,
                "layout": staged_skill_mounts.layout,
            }
        )
    write_trial_json(trial_dir / "skill_staging_meta.json", skill_staging_meta)

    # Copy anthropic_proxy.py into trial dir for container mounting
    proxy_script = Path(__file__).resolve().parent.parent / "baseline" / "_shared" / "anthropic_proxy.py"
    if proxy_script.exists():
        shutil.copy2(proxy_script, trial_dir / "anthropic_proxy.py")

    # Build prompt
    prompt = build_claude_prompt(task_cfg, skill_staged=skill_staged)
    (trial_dir / "llm_user_prompt.txt").write_text(prompt, encoding="utf-8")
    (trial_dir / "llm_system_prompt.txt").write_text(
        f"Claude Code agent ({agent_cli})",
        encoding="utf-8",
    )
    tb.add_event("prompt", "build_prompt", "ok", 0, {"skill_method": skill_method, "skill_staged": skill_staged})
    tb.add_event(
        "skill",
        "stage_skill",
        "ok" if skill_staged else "missing",
        0,
        skill_staging_meta,
    )

    if dry_run:
        (trial_dir / "llm_response.txt").write_text("[DRY RUN - Claude runner]", encoding="utf-8")
        (trial_dir / "generated_code.py").write_text("# dry run\n", encoding="utf-8")
        (trial_dir / "execution_stdout.log").write_text("", encoding="utf-8")
        (trial_dir / "execution_stderr.log").write_text("", encoding="utf-8")
        (trial_dir / "benchmark_result.jsonl").write_text("{}", encoding="utf-8")
        record["status"] = "dry_run"
        traj = tb.build(
            {"dry_run": True, "skill_staged": skill_staged},
            {"skill_staging_meta": "skill_staging_meta.json"},
        )
        write_trial_json(trial_dir / "trajectory.json", traj)
        write_trial_json(trial_dir / "trial_record.json", record)
        return record

    ccr_config_dir = prepare_ccr_config(api_env, trial_dir)
    container_name = _container_name(task_id, trial_num)
    try:
        # Start container
        started = datetime.now()
        container_id = start_eval_container(
            task_cfg=task_cfg,
            trial_dir=trial_dir,
            container_name=container_name,
            repos_dir=repos_dir,
            api_env=api_env,
            skill_staging_dir=skill_staging_dir,
            workspace_skill_dir=workspace_skill_dir,
            ccr_config_dir=ccr_config_dir,
        )
        tb.add_event("docker", "start_container", "ok",
                      round((datetime.now() - started).total_seconds() * 1000, 2))

        # Execute Claude agent
        started = datetime.now()
        agent_rc, agent_stdout, agent_stderr = exec_claude_agent(
            container_id, trial_dir, prompt, skill_staged, timeout_sec=timeout_sec,
        )
        agent_ms = round((datetime.now() - started).total_seconds() * 1000, 2)
        record["claude_agent_rc"] = agent_rc
        (trial_dir / "llm_response.txt").write_text(agent_stdout, encoding="utf-8")
        (trial_dir / "execution_stderr.log").write_text(agent_stderr, encoding="utf-8")
        tb.add_event("llm", "claude_agent", "ok" if agent_rc == 0 else "error", agent_ms,
                      {"return_code": agent_rc})

        # Placeholder generated_code.py (Claude writes files directly)
        (trial_dir / "generated_code.py").write_text(
            "# Code generated by Claude Code CLI agent (files written directly)\n",
            encoding="utf-8",
        )

        # Run tests
        started = datetime.now()
        test_rc, test_stdout, test_stderr = exec_test_runner(container_id)
        test_ms = round((datetime.now() - started).total_seconds() * 1000, 2)
        (trial_dir / "execution_stdout.log").write_text(test_stdout, encoding="utf-8")
        combined_stderr = "\n".join(part for part in [agent_stderr.strip(), test_stderr.strip()] if part).strip()
        (trial_dir / "execution_stderr.log").write_text(combined_stderr, encoding="utf-8")
        (trial_dir / "test_stdout.log").write_text(test_stdout, encoding="utf-8")
        (trial_dir / "test_stderr.log").write_text(test_stderr, encoding="utf-8")
        tb.add_event("validate", "run_tests", "ok" if test_rc == 0 else "error", test_ms,
                      {"return_code": test_rc})

        export_meta = maybe_export_skillsbench_generated_skills(
            task_cfg=task_cfg,
            skill_method=skill_method,
            trial_num=trial_num,
            trial_dir=trial_dir,
            skills_root=skills_root,
        )
        if export_meta is not None:
            tb.add_event(
                "artifact",
                "export_generated_skills",
                "ok",
                0,
                {"file_count": export_meta.get("file_count", 0), "path": export_meta.get("exported_to", "")},
            )

    except Exception as exc:
        error_text = f"{type(exc).__name__}: {exc}"
        (trial_dir / "llm_response.txt").write_text(error_text, encoding="utf-8")
        (trial_dir / "generated_code.py").write_text("# container error\n", encoding="utf-8")
        (trial_dir / "execution_stdout.log").write_text("", encoding="utf-8")
        (trial_dir / "execution_stderr.log").write_text(error_text, encoding="utf-8")
        (trial_dir / "benchmark_result.jsonl").write_text(
            json.dumps({"Process": False, "Result": False, "comments": error_text}),
            encoding="utf-8",
        )
        record["status"] = "container_error"
        record["validation_errors"] = [error_text]
        traj = tb.build({"overall_pass": False, "error_count": 1}, {})
        write_trial_json(trial_dir / "trajectory.json", traj)
        write_trial_json(trial_dir / "trial_record.json", record)
        return record
    finally:
        cleanup_container(container_name)
        if ccr_config_dir is not None:
            shutil.rmtree(ccr_config_dir, ignore_errors=True)

    # Parse Claude log for metadata
    claude_log = trial_dir / "claude_output.jsonl"
    log_info = parse_claude_log(claude_log)
    record["skill_triggered"] = log_info["skill_triggered"]
    record["tool_usage"] = log_info["tool_usage"]
    record["agent_turns"] = log_info["agent_turns"]
    record["claude_input_tokens"] = log_info["total_input_tokens"]
    record["claude_output_tokens"] = log_info["total_output_tokens"]
    record["llm_latency_ms"] = agent_ms
    record["token_source"] = log_info["token_source"]
    record["prompt_tokens"] = log_info["total_input_tokens"] if log_info["usage_seen"] else None
    record["completion_tokens"] = log_info["total_output_tokens"] if log_info["usage_seen"] else None
    if log_info["usage_seen"]:
        record["total_tokens"] = log_info["total_input_tokens"] + log_info["total_output_tokens"]

    # Collect validation results
    validation = collect_validation_results(trial_dir)
    record["validation_level"] = validation["validation_level"]
    record["reward"] = validation["reward"]
    record["test_summary"] = validation["test_summary"]
    record["ctrf_path"] = validation["ctrf_path"]
    record["validation_errors"] = validation["errors"]
    validation_errors = list(validation["errors"])
    if record.get("claude_agent_rc") not in (None, 0):
        validation_errors.append(f"claude agent exited with code {record['claude_agent_rc']}")
    skill_required = skill_staged
    if skill_required and not log_info["skill_triggered"]:
        validation_errors.append("Skill tool was not triggered in a skill-required trial")

    record["validation_errors"] = validation_errors
    record["pass"] = validation["passed"] and not (skill_required and not log_info["skill_triggered"])
    if skill_required and not log_info["skill_triggered"]:
        record["status"] = "skill_not_triggered"
    else:
        record["status"] = "pass" if record["pass"] else "test_failed"

    benchmark_result = {
        "Process": True,
        "Result": record["pass"],
        "validation_type": "pytest",
        "reward": validation["reward"],
        "test_summary": validation["test_summary"],
        "skill_triggered": log_info["skill_triggered"],
        "claude_agent_rc": record.get("claude_agent_rc"),
    }
    (trial_dir / "benchmark_result.jsonl").write_text(
        json.dumps(benchmark_result), encoding="utf-8",
    )

    final_metrics = {
        "event_count": len(tb.events),
        "error_count": sum(1 for e in tb.events if e["status"] == "error"),
        "agent_latency_ms": agent_ms,
        "validation_level": validation["validation_level"],
        "reward": validation["reward"],
        "overall_pass": record["pass"],
        "skill_triggered": log_info["skill_triggered"],
        "agent_turns": log_info["agent_turns"],
        "claude_agent_rc": record.get("claude_agent_rc"),
    }
    if validation["test_summary"]:
        final_metrics["test_summary"] = validation["test_summary"]

    artifacts: dict[str, str] = {
        "claude_output": "claude_output.jsonl",
        "tests": "tests/test.sh",
        "benchmark_result": "benchmark_result.jsonl",
        "skill_staging_meta": "skill_staging_meta.json",
    }
    if (trial_dir / "claude_agent_rc.txt").exists():
        artifacts["claude_agent_rc"] = "claude_agent_rc.txt"
    if (trial_dir / "test_stdout.log").exists():
        artifacts["test_stdout"] = "test_stdout.log"
        artifacts["test_stderr"] = "test_stderr.log"

    traj = tb.build(final_metrics, artifacts)
    write_trial_json(trial_dir / "trajectory.json", traj)
    write_trial_json(trial_dir / "trial_record.json", record)
    return record
