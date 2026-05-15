"""Docker-based Claude Code CLI runner for skill generation.

This module replaces the claude-agent-sdk-based flow (sdk_runner.run_skill_creator_agent)
and evoskill/runtime.run_structured_agent's SDK `query()` loop. Instead of calling the
Python SDK locally, it spawns a Docker container with the pinned claude CLI and runs
the agent there — exactly the same runtime used by the eval phase (scripts/claude_runner.py).

Why: consistency with eval + pinned CLI version 2.1.85 (see Dockerfile.claude). The
container reaches the host's anthropic_proxy on :4000 via --network=host.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any

DEFAULT_IMAGE = "gittaskbench-claude-light:v1"
DEFAULT_TIMEOUT_SEC = 1800
CONTAINER_WORKSPACE = "/workspace"
CONTAINER_SKILLS_DIR = "/root/.claude/skills"


def _unique_container_name(prefix: str) -> str:
    return f"{prefix}-{int(time.time() * 1e6)}-{os.getpid()}-{uuid.uuid4().hex[:6]}"


def _cleanup_container(name: str) -> None:
    subprocess.run(
        ["docker", "rm", "-f", name],
        capture_output=True,
        text=True,
        timeout=30,
    )


def run_agent_in_docker(
    *,
    prompt: str,
    workspace: Path,
    allowed_tools: list[str],
    max_turns: int = 30,
    skills: dict[str, Path] | None = None,
    skills_root_rw: Path | None = None,
    image: str = DEFAULT_IMAGE,
    timeout_sec: int = DEFAULT_TIMEOUT_SEC,
    proxy_port: int = 4000,
    container_name_prefix: str = "r2s-gen",
    extra_env: dict[str, str] | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """Run the claude CLI inside a Docker container and return its events + usage.

    Args:
        prompt: The user prompt string (will be base64-encoded for shell safety).
        workspace: Absolute host path mounted read/write at /workspace in the container.
            The agent writes generated files here; the caller reads from the same path
            after the function returns.
        allowed_tools: e.g. ["Bash", "Read", "Write", "Edit", "Skill"].
        max_turns: hard cap on agent turns (passed via --max-turns if supported).
        skills: mapping {skill_name: host_path}; each gets mounted read-only at
            /root/.claude/skills/<skill_name>.
        image: Docker image to use.
        timeout_sec: kill the run after this many seconds.
        proxy_port: host port where anthropic_proxy.py is listening (uses --network=host
            so the container can reach 127.0.0.1:<port>).
        container_name_prefix: prefix for the ephemeral container name.
        extra_env: additional env vars to pass into the container.
        model: optional model name (sent via --model to the claude CLI).

    Returns:
        {
          "rc": int,                   # claude CLI exit code (0 = success)
          "events": list[dict],        # parsed stream-json events from claude_output.jsonl
          "raw_log_path": Path,        # workspace/claude_output.jsonl
          "usage": {                   # aggregated from events
              "input_tokens": int,
              "output_tokens": int,
              "total_tokens": int,
              "message_count": int,
              "turns": int,
          },
          "stdout": str,               # combined docker exec stdout
          "stderr": str,
          "container_name": str,
          "timed_out": bool,
        }
    """
    workspace = Path(workspace).resolve()
    workspace.mkdir(parents=True, exist_ok=True)

    container_name = _unique_container_name(container_name_prefix)

    docker_run_cmd = [
        "docker", "run", "-d",
        "--name", container_name,
        "--network=host",  # reach host anthropic_proxy at 127.0.0.1:<proxy_port>
        "-v", f"{workspace}:{CONTAINER_WORKSPACE}",
        "-w", CONTAINER_WORKSPACE,
        # Route claude CLI through the host anthropic proxy.
        "-e", f"ANTHROPIC_BASE_URL=http://127.0.0.1:{proxy_port}",
        "-e", "ANTHROPIC_API_KEY=dummy-for-proxy",
        "-e", "NO_PROXY=127.0.0.1,localhost",
        "-e", "no_proxy=127.0.0.1,localhost",
        # Clear any inherited http/https proxy that'd defeat localhost access.
        "-e", "http_proxy=",
        "-e", "https_proxy=",
        "-e", "HTTP_PROXY=",
        "-e", "HTTPS_PROXY=",
    ]

    if model and model.startswith("claude-"):
        # Only set ANTHROPIC_MODEL for real claude model names. Non-claude names
        # (e.g. "glm-5") cause the claude CLI to reject the model at startup;
        # the proxy translates all requests to BACKEND_MODEL anyway, so the
        # env var is only useful for metadata/logging inside the container.
        docker_run_cmd += ["-e", f"ANTHROPIC_MODEL={model}"]

    for key, value in (extra_env or {}).items():
        docker_run_cmd += ["-e", f"{key}={value}"]

    if skills_root_rw is not None:
        # One whole dir mounted RW as /root/.claude/skills. Used when the agent
        # must be able to modify / create skills (e.g. evoskill edit-existing mode).
        skills_host = Path(skills_root_rw).resolve()
        skills_host.mkdir(parents=True, exist_ok=True)
        docker_run_cmd += ["-v", f"{skills_host}:{CONTAINER_SKILLS_DIR}"]
    elif skills:
        # Per-skill RO bind mounts — the common read-only case (skill-creator).
        for skill_name, skill_path in skills.items():
            skill_host = Path(skill_path).resolve()
            if not skill_host.exists():
                continue
            docker_run_cmd += [
                "-v",
                f"{skill_host}:{CONTAINER_SKILLS_DIR}/{skill_name}:ro",
            ]

    docker_run_cmd += [image, "sleep", "infinity"]

    start = subprocess.run(
        docker_run_cmd,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if start.returncode != 0:
        return {
            "rc": -1,
            "events": [],
            "raw_log_path": workspace / "claude_output.jsonl",
            "usage": {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0,
                      "message_count": 0, "turns": 0},
            "stdout": "",
            "stderr": f"docker run failed: {start.stderr.strip()}",
            "container_name": container_name,
            "timed_out": False,
        }

    try:
        prompt_b64 = base64.b64encode(prompt.encode("utf-8")).decode("ascii")
        tools_csv = ",".join(allowed_tools) if allowed_tools else ""

        # Write prompt to a file inside the container, then invoke claude.
        # Mirrors scripts/claude_runner.py's pattern for shell-safe prompt handling.
        model_flag = ""
        if model:
            # Only pass a valid claude model name to the CLI. Non-claude model
            # names (e.g. "glm-5", "gpt-5.2") fail the claude CLI's built-in
            # model validation and cause rc=1. The proxy translates all requests
            # to BACKEND_MODEL regardless, so using a canonical claude name here
            # is safe — it's just for the CLI's own startup validation.
            cli_model = model if model.startswith("claude-") else "claude-sonnet-4-6"
            safe_model = cli_model.replace("'", "'\"'\"'")
            model_flag = f"--model '{safe_model}' "

        shell_script = (
            "set -o pipefail && "
            f'PROMPT_B64="{prompt_b64}" && '
            'printf "%s" "$PROMPT_B64" | base64 -d > /root/.task_instruction.txt && '
            "if ! command -v claude >/dev/null 2>&1; then "
            '  echo "claude CLI not installed in image" | tee /workspace/claude_output.jsonl ; '
            '  printf "%s" "127" > /workspace/claude_agent_rc.txt ; '
            "  exit 0 ; "
            "fi && "
            "claude --verbose --output-format stream-json "
            f"{model_flag}"
            '-p "$(cat /root/.task_instruction.txt)" '
            f'--allowedTools "{tools_csv}" '
            "2>&1 </dev/null | tee /workspace/claude_output.jsonl ; "
            "agent_rc=${PIPESTATUS[0]} ; "
            'printf "%s" "$agent_rc" > /workspace/claude_agent_rc.txt ; '
            "exit 0"
        )

        exec_cmd = ["docker", "exec", container_name, "bash", "-c", shell_script]
        timed_out = False
        try:
            proc = subprocess.run(
                exec_cmd,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
            )
            stdout = proc.stdout
            stderr = proc.stderr
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout.decode("utf-8", errors="replace") if exc.stdout else ""
            stderr = exc.stderr.decode("utf-8", errors="replace") if exc.stderr else ""
            stderr = (stderr + f"\n[docker_runner] timeout after {timeout_sec}s").strip()
            timed_out = True

        # Files the agent created are owned by container root; chown them back
        # to the host user so subsequent Python cleanup (tempdir rmtree, reads,
        # etc.) doesn't hit EPERM.
        host_uid = os.getuid()
        host_gid = os.getgid()
        try:
            subprocess.run(
                ["docker", "exec", container_name, "chown", "-R",
                 f"{host_uid}:{host_gid}", CONTAINER_WORKSPACE],
                capture_output=True, text=True, timeout=60,
            )
        except Exception:
            pass

        rc_file = workspace / "claude_agent_rc.txt"
        rc: int
        if rc_file.exists():
            try:
                rc = int(rc_file.read_text(encoding="utf-8").strip())
            except ValueError:
                rc = -1
        else:
            rc = -1 if timed_out else (proc.returncode if not timed_out else -1)

        log_path = workspace / "claude_output.jsonl"
        events, usage = _parse_stream_jsonl(log_path)

        return {
            "rc": rc,
            "events": events,
            "raw_log_path": log_path,
            "usage": usage,
            "stdout": stdout,
            "stderr": stderr,
            "container_name": container_name,
            "timed_out": timed_out,
        }
    finally:
        _cleanup_container(container_name)


def _parse_stream_jsonl(log_path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Parse claude --output-format stream-json output.

    Accumulates input/output tokens, message counts, and assistant-turn counts.
    """
    events: list[dict[str, Any]] = []
    input_tokens = 0
    output_tokens = 0
    message_count = 0
    turns = 0

    if not log_path.exists():
        return events, {
            "input_tokens": 0, "output_tokens": 0, "total_tokens": 0,
            "message_count": 0, "turns": 0,
        }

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
        message_count += 1

        usage = event.get("usage")
        if isinstance(usage, dict):
            input_tokens += int(usage.get("input_tokens", 0) or 0)
            output_tokens += int(usage.get("output_tokens", 0) or 0)

        msg = event.get("message")
        if isinstance(msg, dict):
            msg_usage = msg.get("usage")
            if isinstance(msg_usage, dict):
                input_tokens += int(msg_usage.get("input_tokens", 0) or 0)
                output_tokens += int(msg_usage.get("output_tokens", 0) or 0)
            if msg.get("role") == "assistant":
                turns += 1
        elif event.get("type") == "assistant":
            turns += 1

    return events, {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "message_count": message_count,
        "turns": turns,
    }


def extract_last_assistant_text(events: list[dict[str, Any]]) -> str:
    """Concatenate text blocks from the LAST assistant message in the stream.

    Used by evoskill to recover the structured JSON the agent emitted, since the
    CLI doesn't natively enforce json_schema output.
    """
    last_text = ""
    for event in events:
        msg = event.get("message")
        if not isinstance(msg, dict) or msg.get("role") != "assistant":
            continue
        parts: list[str] = []
        content = msg.get("content")
        if isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text":
                    parts.append(block.get("text", ""))
        elif isinstance(content, str):
            parts.append(content)
        if parts:
            last_text = "\n".join(parts)
    return last_text
