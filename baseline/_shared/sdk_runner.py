"""Shared runner: runs Claude Code agent via Docker + pinned claude CLI 2.1.85.

Previously called claude-agent-sdk locally; now delegates to docker_runner which
mirrors the eval-phase runtime (scripts/claude_runner.py) so skill generation and
evaluation use the same CLI binary and version.

The Anthropic proxy still runs on the host at 127.0.0.1:4000; the container
reaches it via --network=host.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Optional

try:
    from _shared.docker_runner import run_agent_in_docker  # package import
except ImportError:  # script-style: same dir on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from docker_runner import run_agent_in_docker  # type: ignore

PROXY_PORT = int(os.environ.get("REPO2SKILL_PROXY_PORT", "4000"))
PROXY_SCRIPT = Path(__file__).parent / "anthropic_proxy.py"

_proxy_proc: Optional[subprocess.Popen] = None


def _load_api_config() -> dict[str, str]:
    """Load API config from API_Key.py or env vars."""
    repo_root = Path(__file__).resolve().parents[2]
    api_key_file = repo_root / "API_Key.py"
    cfg: dict[str, str] = {}
    if api_key_file.exists():
        ns: dict[str, Any] = {}
        exec(api_key_file.read_text(encoding="utf-8"), ns)
        cfg["api_key"] = str(ns.get("api_key", ""))
        cfg["base_url"] = str(ns.get("base_url", ""))
        cfg["model"] = str(ns.get("model", "gpt-5.2"))
    cfg["api_key"] = os.environ.get("REPO2SKILL_API_KEY", cfg.get("api_key", ""))
    cfg["base_url"] = os.environ.get("REPO2SKILL_BASE_URL", cfg.get("base_url", ""))
    cfg["model"] = os.environ.get("REPO2SKILL_MODEL", cfg.get("model", "gpt-5.2"))
    api_version = os.environ.get("REPO2SKILL_API_VERSION", "")
    if not api_version and api_key_file.exists():
        import re
        content = api_key_file.read_text(encoding="utf-8")
        m = re.findall(r'^api_version\s*=\s*["\'](.+?)["\']', content, re.MULTILINE)
        if m:
            api_version = m[-1]
    if api_version:
        cfg["api_version"] = api_version
    return cfg


def get_model_name() -> str:
    """Return the configured backend model name."""
    return _load_api_config()["model"]


def _proxy_is_healthy() -> bool:
    """Verify the proxy not only listens on the port but actually responds.

    A bare TCP connect_ex() succeeds even if the proxy process is hung or
    the listener socket is dead but kernel hasn't reaped it yet. Hit /health
    to confirm the server is actually accepting traffic.
    """
    import socket
    from urllib.request import urlopen as _urlopen
    from urllib.error import URLError as _URLError
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(2)
        if s.connect_ex(("127.0.0.1", PROXY_PORT)) != 0:
            return False
    try:
        with _urlopen(f"http://127.0.0.1:{PROXY_PORT}/health", timeout=3) as resp:
            return resp.status == 200
    except (_URLError, OSError, TimeoutError):
        return False


def ensure_proxy_running() -> None:
    """Start Anthropic-to-OpenAI proxy if not already running.

    Performs an active health check rather than just port-listen probe. If a
    stale or hung proxy is detected, kills our managed instance and restarts.
    """
    global _proxy_proc

    if _proxy_is_healthy():
        return

    # Kill any prior managed instance that's no longer healthy.
    if _proxy_proc is not None and _proxy_proc.poll() is None:
        try:
            _proxy_proc.terminate()
            _proxy_proc.wait(timeout=5)
        except Exception:
            try:
                _proxy_proc.kill()
            except Exception:
                pass
    _proxy_proc = None

    api_cfg = _load_api_config()
    env = {
        **os.environ,
        "BACKEND_URL": api_cfg["base_url"],
        "BACKEND_KEY": api_cfg["api_key"],
        "BACKEND_MODEL": api_cfg["model"],
        "PROXY_PORT": str(PROXY_PORT),
    }
    if api_cfg.get("api_version"):
        env["BACKEND_API_VERSION"] = api_cfg["api_version"]

    _proxy_proc = subprocess.Popen(
        [sys.executable, str(PROXY_SCRIPT)],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    for _ in range(15):
        time.sleep(1)
        if _proxy_is_healthy():
            return
    raise RuntimeError("Anthropic proxy failed to start within 15s")


def _build_default_prompt(ws: Path, repo_name: str, source_rel_paths: list[str] | None = None) -> str:
    """Build the default single-shot skill creation prompt (v1, v1.5)."""
    source_lines = "".join(f"- {ws}/{p} — library source code\n" for p in (source_rel_paths or []))
    source_step = (
        "3. Read the library source files listed above. Use them to identify specific\n"
        "   implementation details and include `inspect.getsource()` guidance in\n"
        "   SKILL.md so solvers can ground claims in the installed library.\n"
    ) if source_rel_paths else ""
    n = 3 + (1 if source_rel_paths else 0)
    return (
        f"Your working directory is {ws}. "
        f"Create a complete skill package for the **{repo_name}** project.\n\n"
        "Files in your working directory:\n"
        f"- {ws}/instruction.md — task description\n"
        f"- {ws}/context.md — reference documentation\n"
        + source_lines +
        f"- {ws}/output/ — write your output here\n\n"
        "Steps:\n"
        f"1. Read {ws}/instruction.md to understand the task.\n"
        f"2. Read {ws}/context.md for reference documentation.\n"
        + source_step +
        f"{n}. Use the skill-creator skill to guide your skill creation.\n"
        f"{n + 1}. Write the skill package to {ws}/output/.\n\n"
        f"Write the complete skill package to {ws}/output/. "
        "Follow the skill-creator skill's guidance on structure — "
        "the skill package should include SKILL.md and optionally references/ and scripts/ as needed.\n\n"
        f"IMPORTANT: You MUST write {ws}/output/SKILL.md before finishing.\n"
        "IMPORTANT: The SKILL.md MUST start with YAML frontmatter in exactly this format:\n"
        "---\n"
        "name: skill-name-lowercase-with-hyphens\n"
        "description: One complete sentence describing what this skill does and when to use it.\n"
        "---\n"
        "Only `name` and `description` are required frontmatter fields. "
        "Do NOT use `title`, `summary`, `version`, or any other top-level YAML keys before the closing `---`."
    )


def _build_v2_eval_loop_prompt(ws: Path, repo_name: str, source_rel_paths: list[str] | None = None) -> str:
    """Build the v2 eval-refine loop prompt with self-evaluation iterations."""
    source_note = ""
    if source_rel_paths:
        paths_list = "\n".join(f"  - {ws}/{p}" for p in source_rel_paths)
        source_note = (
            f"NOTE: Library source files are available — read them before drafting:\n"
            f"{paths_list}\n"
            f"Include `inspect.getsource()` guidance in SKILL.md so solvers can ground "
            f"claims in the installed library.\n\n"
        )
    source_lines = "".join(f"- {ws}/{p} — library source code\n" for p in (source_rel_paths or []))
    return (
        source_note +
        f"Your working directory is {ws}. "
        f"Create a high-quality skill package for the **{repo_name}** project "
        "using an iterative draft-evaluate-refine loop.\n\n"
        "Files in your working directory:\n"
        f"- {ws}/instruction.md — task description (what the skill should help accomplish)\n"
        f"- {ws}/context.md — reference documentation\n"
        + source_lines +
        f"- {ws}/output/ — write your FINAL output here\n"
        f"- {ws}/iterations/ — use this for intermediate drafts and eval results\n\n"
        "## Process: Draft → Evaluate → Refine (3 iterations max)\n\n"
        "### Iteration 1: Initial Draft\n"
        f"1. Read {ws}/instruction.md to understand the task.\n"
        f"2. Read {ws}/context.md for reference documentation.\n"
        "3. Use the skill-creator skill to guide your skill creation.\n"
        f"4. Write your first draft to {ws}/iterations/iter_1/SKILL.md "
        "(and references/, scripts/ if needed).\n\n"
        "### Iteration 1: Self-Evaluation\n"
        f"5. Write a Python evaluation script at {ws}/iterations/iter_1/eval.py that checks:\n"
        "   - Does SKILL.md cover ALL key concepts from instruction.md?\n"
        "   - Does it reference the important domain knowledge from context.md?\n"
        "   - Is the skill actionable — would an LLM using this skill produce correct output?\n"
        "   - Are there logical gaps or missing edge cases?\n"
        "   - Does the structure follow skill-creator best practices (frontmatter, progressive disclosure)?\n"
        "   The script should print a score (0-100) and list specific issues found.\n"
        f"6. Run the eval script: `python {ws}/iterations/iter_1/eval.py`\n"
        f"7. Write eval results to {ws}/iterations/iter_1/eval_results.txt\n\n"
        "### Iteration 2: Refine Based on Evaluation\n"
        "8. Read the eval results and identify the top issues to fix.\n"
        f"9. Write an improved version to {ws}/iterations/iter_2/SKILL.md, "
        "addressing each identified issue.\n"
        f"10. Write and run a new eval script at {ws}/iterations/iter_2/eval.py "
        "that checks the same criteria plus verifies the issues from iteration 1 are fixed.\n"
        f"11. Write eval results to {ws}/iterations/iter_2/eval_results.txt\n\n"
        "### Iteration 3: Final Polish (if score < 85)\n"
        "12. If iteration 2 score >= 85, skip to the final step.\n"
        "13. Otherwise, do one more refinement pass → write to iterations/iter_3/.\n\n"
        "### Final Output\n"
        "14. Copy the best iteration's skill package (SKILL.md + references/ + scripts/) "
        f"to {ws}/output/.\n"
        f"15. Write a brief {ws}/output/eval_summary.txt with: "
        "iteration scores, key improvements made, and final quality assessment.\n\n"
        f"IMPORTANT: You MUST write {ws}/output/SKILL.md before finishing.\n"
        "IMPORTANT: Actually RUN the eval scripts via Bash — do not just write them.\n"
        "IMPORTANT: Each iteration's SKILL.md should be a COMPLETE rewrite, not a diff.\n"
        "IMPORTANT: The final SKILL.md MUST start with YAML frontmatter in exactly this format:\n"
        "---\n"
        "name: skill-name-lowercase-with-hyphens\n"
        "description: One complete sentence describing what this skill does and when to use it.\n"
        "---\n"
        "Only `name` and `description` are required frontmatter fields. "
        "Do NOT use `title`, `summary`, `version`, or any other top-level YAML keys before the closing `---`."
    )


def _build_agnostic_prompt(ws: Path, repo_name: str, guide_version: str = "v1", source_rel_paths: list[str] | None = None) -> str:
    """Build a task-agnostic library skill creation prompt."""
    source_lines = "".join(f"- {ws}/{p} — library source code\n" for p in (source_rel_paths or []))
    return (
        f"Your working directory is {ws}. "
        f"Create a general-purpose, task-agnostic skill package for the **{repo_name}** library.\n\n"
        "This skill should help an agent solve ANY task involving this library, not a specific one.\n\n"
        "Files in your working directory:\n"
        f"- {ws}/context.md — library reference documentation\n"
        + source_lines +
        f"- {ws}/output/ — write your output here\n\n"
        "Steps:\n"
        f"1. Read {ws}/context.md for library documentation.\n"
        "2. Use the skill-creator skill to guide your skill creation.\n"
        f"3. Write the skill package to {ws}/output/.\n\n"
        "Focus on:\n"
        "- Core API patterns and function signatures\n"
        "- Common workflows and usage patterns\n"
        "- Important gotchas and failure modes\n"
        "- Installation and setup requirements\n\n"
        f"Write the complete skill package to {ws}/output/. "
        "Follow the skill-creator skill's guidance on structure — "
        "the skill package should include SKILL.md and optionally references/ and scripts/ as needed.\n\n"
        f"IMPORTANT: You MUST write {ws}/output/SKILL.md before finishing.\n"
        "IMPORTANT: The SKILL.md MUST start with YAML frontmatter in exactly this format:\n"
        "---\n"
        "name: skill-name-lowercase-with-hyphens\n"
        "description: One complete sentence describing what this skill does and when to use it.\n"
        "---\n"
        "Only `name` and `description` are required frontmatter fields. "
        "Do NOT use `title`, `summary`, `version`, or any other top-level YAML keys before the closing `---`."
    )


async def run_skill_creator_agent(
    skill_guide_dir: Path,
    instruction: str,
    context_doc: str,
    repo_name: str,
    guide_version: str = "v1",
    max_turns: int = 20,
    custom_prompt: str | None = None,
    extra_files: dict[str, str] | None = None,
    scope: str = "task",
) -> tuple[dict[str, str], dict[str, Any]]:
    """Run Claude Code agent to generate a skill package (Docker-backed).

    The signature stays `async` for back-compat with existing callers that use
    `asyncio.run(...)`, but the implementation is synchronous Docker invocation.
    """
    ensure_proxy_running()

    with tempfile.TemporaryDirectory(prefix=f"skill_creator_{guide_version}_") as workspace:
        ws = Path(workspace)

        # Prepare skill-creator guide as a mountable dir (read-only).
        guide_stage = ws / "_skill_guide"
        guide_stage.mkdir(parents=True)
        for item in skill_guide_dir.iterdir():
            if item.name in ("generate_skill.py", "__pycache__", "LICENSE.txt"):
                continue
            dest = guide_stage / item.name
            if item.is_dir():
                shutil.copytree(item, dest)
            elif item.is_file():
                shutil.copy2(item, dest)

        if scope == "agnostic":
            (ws / "instruction.md").write_text("(No task-specific instruction — generating library-level skill)", encoding="utf-8")
        else:
            (ws / "instruction.md").write_text(instruction, encoding="utf-8")
        (ws / "context.md").write_text(context_doc, encoding="utf-8")
        (ws / "output").mkdir()
        (ws / "iterations").mkdir()

        if extra_files:
            for rel_path, content in extra_files.items():
                dest = ws / rel_path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(content, encoding="utf-8")

        source_rel_paths = list(extra_files.keys()) if extra_files else None
        # The agent sees /workspace = ws, so rewrite prompt paths to use that.
        CONTAINER_WS = Path("/workspace")
        if custom_prompt:
            prompt = custom_prompt
        elif scope == "agnostic":
            prompt = _build_agnostic_prompt(CONTAINER_WS, repo_name, guide_version, source_rel_paths=source_rel_paths)
        elif guide_version == "v2":
            prompt = _build_v2_eval_loop_prompt(CONTAINER_WS, repo_name, source_rel_paths=source_rel_paths)
        else:
            prompt = _build_default_prompt(CONTAINER_WS, repo_name, source_rel_paths=source_rel_paths)

        api_cfg = _load_api_config()

        MAX_ATTEMPTS = 3
        total_input_tokens = 0
        total_output_tokens = 0
        message_count = 0
        attempt_status = "ok"
        attempts_used = 0
        last_error: str | None = None

        for attempt in range(1, MAX_ATTEMPTS + 1):
            attempts_used = attempt
            try:
                ensure_proxy_running()
            except Exception as _proxy_err:
                print(f"    Proxy restart failed before attempt {attempt}: {_proxy_err}")

            result = run_agent_in_docker(
                prompt=prompt,
                workspace=ws,
                allowed_tools=["Skill", "Read", "Write", "Bash"],
                max_turns=max_turns,
                skills={"skill-creator": guide_stage},
                proxy_port=PROXY_PORT,
                container_name_prefix=f"r2s-{guide_version}",
                model=api_cfg.get("model") or None,
            )

            total_input_tokens += result["usage"]["input_tokens"]
            total_output_tokens += result["usage"]["output_tokens"]
            message_count += result["usage"]["message_count"]

            output_skill = ws / "output" / "SKILL.md"
            if output_skill.exists() and output_skill.stat().st_size > 50:
                attempt_status = "ok"
                last_error = None
                break

            last_error = (
                f"claude rc={result['rc']} timed_out={result['timed_out']}"
                if result["rc"] != 0 or result["timed_out"]
                else "no SKILL.md produced"
            )
            attempt_status = f"docker_failed_attempt_{attempt}"
            if attempt < MAX_ATTEMPTS:
                print(f"    Retrying (attempt {attempt + 1}/{MAX_ATTEMPTS}): {last_error}")
                try:
                    output_dir = ws / "output"
                    if output_dir.exists():
                        shutil.rmtree(output_dir)
                    output_dir.mkdir()
                    iterations_dir = ws / "iterations"
                    if iterations_dir.exists():
                        shutil.rmtree(iterations_dir)
                    iterations_dir.mkdir()
                except OSError:
                    pass

        usage_summary = {
            "input_tokens": total_input_tokens,
            "output_tokens": total_output_tokens,
            "total_tokens": total_input_tokens + total_output_tokens,
            "model": api_cfg["model"],
            "message_count": message_count,
            "attempts": attempts_used,
            "status": attempt_status,
            "runner": "docker+claude-cli-2.1.85",
        }
        if last_error:
            usage_summary["error"] = last_error

        output_dir = ws / "output"
        result_files: dict[str, str] = {}

        if output_dir.exists():
            for f in output_dir.rglob("*"):
                if f.is_file():
                    rel = str(f.relative_to(output_dir))
                    try:
                        result_files[rel] = f.read_text(encoding="utf-8")
                    except UnicodeDecodeError:
                        pass

        if "SKILL.md" not in result_files:
            for f in ws.rglob("SKILL.md"):
                if "_skill_guide" not in str(f) and f.stat().st_size > 100:
                    result_files["SKILL.md"] = f.read_text(encoding="utf-8")
                    break

        return result_files, usage_summary
