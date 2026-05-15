#!/usr/bin/env python3
"""Direct-LLM runner for the ``noskill`` baseline.

No Claude Code CLI, no agent loop, no skill staging. A single host-side
LLM call produces Python code, which is written into the trial workspace
and then exercised inside a Docker container alongside ``test.sh``.

The container is still required because task validation runs through
``tests/test.sh`` (which produces ``logs/verifier/ctrf.json`` and
``logs/verifier/reward.txt``), so noskill still depends on the same
Docker image used by the Claude runner.
"""

from __future__ import annotations

import json
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from claude_runner import (
    CONTAINER_AGENT_OUTPUT,
    CONTAINER_INPUT,
    CONTAINER_OUTPUT,
    cleanup_container,
    collect_validation_results,
    exec_test_runner,
    start_eval_container,
)
from eval_shared import TrajectoryBuilder, source_label, write_trial_json


LLM_MAX_TOKENS = 4096
LLM_TEMPERATURE = 0.2
DOCS_DIGEST_MAX_CHARS = 8000


def _container_name(task_id: str, trial_num: int) -> str:
    """Generate a unique container name for parallel safety.

    Microsecond timestamp + PID so concurrent runs across methods don't
    collide on the seconds field.
    """
    import os as _os
    ts_us = int(time.time() * 1_000_000)
    pid = _os.getpid()
    safe_id = re.sub(r"[^a-zA-Z0-9_.-]", "-", task_id)
    return f"r2s-noskill-{safe_id}-t{trial_num}-{ts_us}-{pid}"


def _read_docs_digest(docs_dir: Path, max_chars: int = DOCS_DIGEST_MAX_CHARS) -> str:
    if not docs_dir.exists():
        return ""
    parts: list[str] = []
    total = 0
    text_suffixes = {".md", ".mdx", ".txt", ".rst"}
    for path in sorted(docs_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in text_suffixes:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(docs_dir)
        block = f"\n## {rel}\n{text.strip()}\n"
        if total + len(block) > max_chars:
            remaining = max_chars - total
            if remaining > 0:
                parts.append(block[:remaining])
            break
        parts.append(block)
        total += len(block)
    return "".join(parts).strip()


def _build_noskill_prompt(
    task_cfg: dict[str, Any],
    instruction_text: str,
    docs_digest: str,
) -> tuple[str, str]:
    submission_kind = task_cfg.get("submission_kind", "script")
    expected_output = task_cfg.get("expected_output_file") or ""

    if submission_kind == "agent_output":
        output_contract = (
            "Your response will be saved as the agent output Python module. "
            "It must be importable by the hidden test harness and define any "
            "callables the instruction specifies (e.g. ``solve``)."
        )
    else:
        target = f"{CONTAINER_OUTPUT}/{expected_output}" if expected_output else f"{CONTAINER_OUTPUT}/output.txt"
        output_contract = (
            f"Your code will be executed with ``python {CONTAINER_AGENT_OUTPUT}`` "
            f"inside the container. Read inputs from ``{CONTAINER_INPUT}/`` and "
            f"write the final output to ``{target}``."
        )

    system_msg = (
        "You are a senior Python engineer solving a coding benchmark task. "
        "Return ONLY a single Python code block (```python ... ```) containing "
        "a self-contained solution. Do not include narration, multiple blocks, "
        "or explanations before or after the code block."
    )

    user_msg = (
        f"{instruction_text.strip()}\n\n"
        f"# I/O contract\n{output_contract}\n\n"
        f"# Reference documentation (truncated)\n{docs_digest or '(none)'}\n"
    )
    return system_msg, user_msg


def _extract_python_code(text: str) -> str:
    """Extract Python source from a fenced markdown code block."""
    match = re.search(r"```python\s*\n(.*?)```", text, re.DOTALL)
    if match:
        return match.group(1).rstrip() + "\n"
    match = re.search(r"```\s*\n(.*?)```", text, re.DOTALL)
    if match:
        return match.group(1).rstrip() + "\n"
    # Fallback: treat the entire response as code.
    return text.rstrip() + "\n"


def _call_llm(
    api_env: dict[str, str],
    system: str,
    user: str,
    temperature: float = LLM_TEMPERATURE,
) -> tuple[str, dict[str, Any]]:
    """Call an OpenAI-compatible chat completion endpoint from the host."""
    from openai import OpenAI  # type: ignore[import-not-found]

    client_kwargs: dict[str, Any] = {
        "api_key": api_env["api_key"],
        "base_url": api_env.get("base_url") or None,
    }
    if api_env.get("api_version"):
        client_kwargs["default_query"] = {"api-version": api_env["api_version"]}
    client = OpenAI(**client_kwargs)
    model = api_env.get("model") or "gpt-4o-mini"

    started = datetime.now()
    call_kwargs = dict(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=temperature,
        max_tokens=LLM_MAX_TOKENS,
    )
    try:
        resp = client.chat.completions.create(**call_kwargs)
    except Exception as e:
        err_str = str(e).lower()
        if "temperature" in err_str:
            print(f"[noskill] temperature={temperature} rejected, retrying with temperature=1")
            call_kwargs["temperature"] = 1
            resp = client.chat.completions.create(**call_kwargs)
        elif "max_tokens" in err_str:
            print("[noskill] max_tokens rejected, retrying with max_completion_tokens")
            call_kwargs.pop("max_tokens", None)
            call_kwargs["max_completion_tokens"] = LLM_MAX_TOKENS
            resp = client.chat.completions.create(**call_kwargs)
        else:
            raise
    elapsed_ms = round((datetime.now() - started).total_seconds() * 1000, 2)

    content = resp.choices[0].message.content or ""
    usage_dict: dict[str, Any] = {"latency_ms": elapsed_ms}
    usage = getattr(resp, "usage", None)
    if usage is not None:
        usage_dict["prompt_tokens"] = getattr(usage, "prompt_tokens", None)
        usage_dict["completion_tokens"] = getattr(usage, "completion_tokens", None)
        usage_dict["total_tokens"] = getattr(usage, "total_tokens", None)
    return content, usage_dict


def _exec_generated_script(container_id: str, timeout_sec: int = 180) -> tuple[int, str, str]:
    """Run ``python /workspace/agent_output.py`` inside the container.

    Used for script-kind tasks so the LLM's solution writes its output files
    into ``/workspace/output/`` before ``test.sh`` validates them.
    """
    cmd = [
        "docker", "exec", container_id, "bash", "-c",
        f"cd /workspace && python {CONTAINER_AGENT_OUTPUT}",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec)
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", f"Generated script timeout after {timeout_sec}s"
    except Exception as exc:
        return -1, "", f"Generated script error: {exc}"


def run_noskill_trial(
    task_cfg: dict[str, Any],
    trial_num: int,
    skill_method: str,
    skills_root: Path,
    results_dir: Path,
    repos_dir: Path,
    api_env: dict[str, str],
    dry_run: bool = False,
    timeout_sec: int = 600,
) -> dict[str, Any]:
    """Run a single trial using a direct LLM call (noskill baseline)."""
    task_id = task_cfg["task_id"]
    trial_dir = results_dir / task_id / f"trial_{trial_num:03d}"
    trial_dir.mkdir(parents=True, exist_ok=True)
    (trial_dir / "output").mkdir(exist_ok=True)

    model_name = api_env.get("model") or "direct-llm"
    tb = TrajectoryBuilder(task_id, trial_num, model_name)

    record: dict[str, Any] = {
        "task_id": task_id,
        "source_type": task_cfg.get("source_type"),
        "repo_name": task_cfg.get("repo_name"),
        "source": source_label(task_cfg.get("source_type"), task_cfg.get("repo_name")),
        "skill_method": skill_method,
        "trial": trial_num,
        "timestamp": datetime.now().isoformat(),
        "runner": "noskill",
        "agent_cli": "direct_llm",
        "validation_level": 0,
        "reward": 0.0,
        "validation_errors": [],
        "test_summary": None,
        "ctrf_path": None,
        "pass": False,
        "skill_triggered": False,
        "tool_usage": {},
        "agent_turns": 1,
        "llm_latency_ms": None,
        "prompt_tokens": None,
        "completion_tokens": None,
        "total_tokens": None,
    }

    instruction_src = task_cfg["instruction_path"]
    instruction_text = instruction_src.read_text(encoding="utf-8") if instruction_src.exists() else ""
    (trial_dir / "instruction.md").write_text(instruction_text, encoding="utf-8")

    docs_digest = _read_docs_digest(task_cfg["context_docs_dir"])
    system_msg, user_msg = _build_noskill_prompt(task_cfg, instruction_text, docs_digest)
    (trial_dir / "llm_system_prompt.txt").write_text(system_msg, encoding="utf-8")
    (trial_dir / "llm_user_prompt.txt").write_text(user_msg, encoding="utf-8")
    tb.add_event("prompt", "build_prompt", "ok", 0, {"skill_method": skill_method})

    if dry_run:
        (trial_dir / "llm_response.txt").write_text("[DRY RUN - noskill runner]", encoding="utf-8")
        (trial_dir / "generated_code.py").write_text("# dry run\n", encoding="utf-8")
        (trial_dir / "agent_output.py").write_text("# dry run\n", encoding="utf-8")
        (trial_dir / "execution_stdout.log").write_text("", encoding="utf-8")
        (trial_dir / "execution_stderr.log").write_text("", encoding="utf-8")
        (trial_dir / "benchmark_result.jsonl").write_text("{}", encoding="utf-8")
        record["status"] = "dry_run"
        traj = tb.build({"dry_run": True}, {})
        write_trial_json(trial_dir / "trajectory.json", traj)
        write_trial_json(trial_dir / "trial_record.json", record)
        return record

    # ---- 1) Host-side LLM call ---------------------------------------------
    try:
        started = datetime.now()
        response_text, usage = _call_llm(api_env, system_msg, user_msg)
        llm_ms = round((datetime.now() - started).total_seconds() * 1000, 2)
    except Exception as exc:
        error_text = f"{type(exc).__name__}: {exc}"
        (trial_dir / "llm_response.txt").write_text(error_text, encoding="utf-8")
        (trial_dir / "generated_code.py").write_text("# llm error\n", encoding="utf-8")
        (trial_dir / "agent_output.py").write_text("# llm error\n", encoding="utf-8")
        (trial_dir / "execution_stdout.log").write_text("", encoding="utf-8")
        (trial_dir / "execution_stderr.log").write_text(error_text, encoding="utf-8")
        (trial_dir / "benchmark_result.jsonl").write_text(
            json.dumps({"Process": False, "Result": False, "comments": error_text}),
            encoding="utf-8",
        )
        tb.add_event("llm", "direct_llm", "error", 0, {"error": error_text})
        record["status"] = "llm_error"
        record["validation_errors"] = [error_text]
        traj = tb.build({"overall_pass": False, "error_count": 1}, {})
        write_trial_json(trial_dir / "trajectory.json", traj)
        write_trial_json(trial_dir / "trial_record.json", record)
        return record

    (trial_dir / "llm_response.txt").write_text(response_text, encoding="utf-8")
    code = _extract_python_code(response_text)
    (trial_dir / "generated_code.py").write_text(code, encoding="utf-8")
    (trial_dir / "agent_output.py").write_text(code, encoding="utf-8")
    record["llm_latency_ms"] = llm_ms
    record["prompt_tokens"] = usage.get("prompt_tokens")
    record["completion_tokens"] = usage.get("completion_tokens")
    record["total_tokens"] = usage.get("total_tokens")
    tb.add_event(
        "llm",
        "direct_llm",
        "ok",
        llm_ms,
        {
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
        },
    )

    # ---- 2) Container: run script (if script-kind) + test.sh ---------------
    container_name = _container_name(task_id, trial_num)
    script_stdout = ""
    script_stderr = ""
    try:
        started = datetime.now()
        container_id = start_eval_container(
            task_cfg=task_cfg,
            trial_dir=trial_dir,
            container_name=container_name,
            repos_dir=repos_dir,
            # noskill does not leak any API credentials into the container
            api_env={},
            skill_staging_dir=None,
            workspace_skill_dir=None,
            ccr_config_dir=None,
        )
        tb.add_event(
            "docker",
            "start_container",
            "ok",
            round((datetime.now() - started).total_seconds() * 1000, 2),
        )

        if task_cfg.get("submission_kind", "script") != "agent_output":
            started = datetime.now()
            script_rc, script_stdout, script_stderr = _exec_generated_script(container_id)
            script_ms = round((datetime.now() - started).total_seconds() * 1000, 2)
            tb.add_event(
                "exec",
                "run_generated_script",
                "ok" if script_rc == 0 else "error",
                script_ms,
                {"return_code": script_rc},
            )

        started = datetime.now()
        test_rc, test_stdout, test_stderr = exec_test_runner(container_id)
        test_ms = round((datetime.now() - started).total_seconds() * 1000, 2)
        combined_stdout = "\n".join(
            part for part in [script_stdout.strip(), test_stdout.strip()] if part
        ).strip()
        combined_stderr = "\n".join(
            part for part in [script_stderr.strip(), test_stderr.strip()] if part
        ).strip()
        (trial_dir / "execution_stdout.log").write_text(combined_stdout, encoding="utf-8")
        (trial_dir / "execution_stderr.log").write_text(combined_stderr, encoding="utf-8")
        (trial_dir / "test_stdout.log").write_text(test_stdout, encoding="utf-8")
        (trial_dir / "test_stderr.log").write_text(test_stderr, encoding="utf-8")
        tb.add_event(
            "validate",
            "run_tests",
            "ok" if test_rc == 0 else "error",
            test_ms,
            {"return_code": test_rc},
        )
    except Exception as exc:
        error_text = f"{type(exc).__name__}: {exc}"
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

    # ---- 3) Collect validation results -------------------------------------
    validation = collect_validation_results(trial_dir)
    record["validation_level"] = validation["validation_level"]
    record["reward"] = validation["reward"]
    record["test_summary"] = validation["test_summary"]
    record["ctrf_path"] = validation["ctrf_path"]
    record["validation_errors"] = list(validation["errors"])
    record["pass"] = validation["passed"]
    record["status"] = "pass" if record["pass"] else "test_failed"

    benchmark_result = {
        "Process": True,
        "Result": record["pass"],
        "validation_type": "pytest",
        "reward": validation["reward"],
        "test_summary": validation["test_summary"],
        "skill_triggered": False,
    }
    (trial_dir / "benchmark_result.jsonl").write_text(
        json.dumps(benchmark_result), encoding="utf-8",
    )

    final_metrics = {
        "event_count": len(tb.events),
        "error_count": sum(1 for e in tb.events if e["status"] == "error"),
        "agent_latency_ms": llm_ms,
        "validation_level": validation["validation_level"],
        "reward": validation["reward"],
        "overall_pass": record["pass"],
        "skill_triggered": False,
        "agent_turns": 1,
    }
    if validation["test_summary"]:
        final_metrics["test_summary"] = validation["test_summary"]

    artifacts: dict[str, str] = {
        "agent_output": "agent_output.py",
        "benchmark_result": "benchmark_result.jsonl",
    }
    if (trial_dir / "test_stdout.log").exists():
        artifacts["test_stdout"] = "test_stdout.log"
        artifacts["test_stderr"] = "test_stderr.log"

    traj = tb.build(final_metrics, artifacts)
    write_trial_json(trial_dir / "trajectory.json", traj)
    write_trial_json(trial_dir / "trial_record.json", record)
    return record
