#!/usr/bin/env python3
"""Run evaluations from standardized skill_evaluation bundles.

Evaluation input:
    skill_evaluation/{source}/{collection_slug}/{task_id}/

Skill input:
    generated_skills/{method}/{source}/{collection_slug}/tasks/{task_id}/

Each generated skill leaf exposes ``SKILL.md`` at the leaf root with optional
``scripts/`` or ``references/``.  The runtime mode is derived entirely from
``--skill-method`` — there is no longer an explicit ``--mode`` flag.
"""

from __future__ import annotations

import argparse
import csv
import json
import traceback
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    try:
        import tomli as tomllib  # type: ignore[no-redef]
    except ModuleNotFoundError:  # pragma: no cover
        tomllib = None  # type: ignore[assignment]

from claude_runner import cleanup_orphaned_containers, run_claude_trial
from generated_skills_layout import has_skill_package, skill_base_dir
from noskill_runner import run_noskill_trial
from parallel_utils import parallel_map
from runtime_config import load_api_config, load_claude_api_config, load_runtime_config
from skill_method_profiles import runner_for

ROOT = Path(__file__).resolve().parent.parent
RESULTS_BASE_DIR = ROOT / "results"
RESULTS_DIR = RESULTS_BASE_DIR
SKILL_EVALUATION_DIR = ROOT / "skill_evaluation"
GENERATED_SKILLS_DIR = ROOT / "generated_skills"
REPOS_DIR = ROOT / "repos"
MODEL_NAME: str | None = None
RUN_ID: str | None = None

CONTAINER_ROOT = "/workspace"
CONTAINER_INPUT = "/workspace/input"
CONTAINER_OUTPUT = "/workspace/output"
CONTAINER_DOCS = "/workspace/docs"
CONTAINER_SKILL = "/workspace/skill"
CONTAINER_REFERENCE_REPO = "/workspace/reference_repo"
CONTAINER_AGENT_OUTPUT = "/workspace/agent_output.py"

SCHEMA_VERSION = "4.0"
TRAJECTORY_KIND = "code_repo.skill_evaluation_eval"
REQUIRED_TRIAL_FILES = [
    "trajectory.json",
    "trial_record.json",
    "llm_system_prompt.txt",
    "llm_user_prompt.txt",
    "llm_response.txt",
    "generated_code.py",
    "execution_stdout.log",
    "execution_stderr.log",
    "benchmark_result.jsonl",
]


def _create_run_results_dir(base_dir: Path, method: str | None = None, model_name: str | None = None) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    parts = ["results"]
    if method:
        parts.append(method)
    if model_name:
        parts.append(model_name)
    parts.append(ts)
    prefix = "_".join(parts)
    candidate = base_dir / prefix
    if not candidate.exists():
        candidate.mkdir(parents=True, exist_ok=True)
        return candidate
    for idx in range(1, 1000):
        alt = base_dir / f"{prefix}_{idx:03d}"
        if not alt.exists():
            alt.mkdir(parents=True, exist_ok=True)
            return alt
    candidate.mkdir(parents=True, exist_ok=True)
    return candidate


def _parse_simple_toml_value(raw: str) -> Any:
    raw = raw.strip()
    if raw.startswith(("'", '"')) and raw.endswith(("'", '"')) and len(raw) >= 2:
        return raw[1:-1]
    if raw.lower() in {"true", "false"}:
        return raw.lower() == "true"
    if raw.lower() in {"null", "none"}:
        return None
    try:
        return int(raw)
    except ValueError:
        pass
    try:
        return float(raw)
    except ValueError:
        return raw


def _simple_toml_load(text: str) -> dict[str, Any]:
    data: dict[str, Any] = {}
    current = data
    for raw_line in text.splitlines():
        in_quote: str | None = None
        chars: list[str] = []
        for ch in raw_line:
            if ch in {"'", '"'}:
                in_quote = None if in_quote == ch else (ch if in_quote is None else in_quote)
            if ch == "#" and in_quote is None:
                break
            chars.append(ch)
        line = "".join(chars).strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            current = data
            for part in section.split("."):
                current = current.setdefault(part.strip(), {})
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        current[key.strip()] = _parse_simple_toml_value(value)
    return data


def load_toml(path: Path) -> dict[str, Any]:
    if tomllib is not None:
        with open(path, "rb") as fh:
            return tomllib.load(fh)
    return _simple_toml_load(path.read_text(encoding="utf-8"))


def source_label(source_type: str | None, repo_name: str | None) -> str:
    prefix_map = {"code_repo": "repo", "code_doc": "doc", "domain_knowledge_doc": "cl"}
    prefix = prefix_map.get((source_type or "").strip(), (source_type or "unknown").strip() or "unknown")
    name = (repo_name or "").strip()
    return f"{prefix}_{name}" if name else prefix



def mean_metric(records: list[dict[str, Any]], key: str, digits: int = 2) -> float | None:
    values: list[float] = []
    for record in records:
        value = record.get(key)
        if isinstance(value, bool) or value is None:
            continue
        if isinstance(value, (int, float)):
            values.append(float(value))
    if not values:
        return None
    return round(sum(values) / len(values), digits)


def mean_bool_metric(records: list[dict[str, Any]], key: str, digits: int = 2) -> float | None:
    values: list[float] = []
    for record in records:
        value = record.get(key)
        if value is None:
            continue
        values.append(1.0 if bool(value) else 0.0)
    if not values:
        return None
    return round(sum(values) / len(values), digits)


def skipped_after_pass_record(task_cfg: dict[str, Any], trial_num: int) -> dict[str, Any]:
    return {
        "task_id": task_cfg.get("task_id"),
        "source_type": task_cfg.get("source_type"),
        "repo_name": task_cfg.get("repo_name"),
        "source": source_label(task_cfg.get("source_type"), task_cfg.get("repo_name")),
        "trial": trial_num,
        "timestamp": datetime.now().isoformat(),
        "validation_level": 0,
        "reward": None,
        "validation_errors": [],
        "test_summary": None,
        "ctrf_path": None,
        "pass": None,
        "llm_latency_ms": None,
        "prompt_tokens": None,
        "completion_tokens": None,
        "total_tokens": None,
        "status": "skipped_after_pass",
    }




def load_skill_evaluation(skill_evaluation_dir: Path, source_filter: str = "all") -> dict[str, dict[str, Any]]:
    tasks: dict[str, dict[str, Any]] = {}
    if not skill_evaluation_dir.exists():
        return tasks
    for task_file in sorted(skill_evaluation_dir.glob("*/*/*/task.toml")):
        task_root = task_file.parent
        source_type = task_root.parent.parent.name
        if source_filter != "all" and source_type != source_filter:
            continue
        data = load_toml(task_file)
        task_meta = data.get("task", {})
        runtime = data.get("runtime", {})
        submission = data.get("submission", {})
        expected = data.get("expected", {})
        context = data.get("context", {})
        validation = data.get("validation", {})
        skill = data.get("skill", {})
        evaluation = data.get("evaluation", {})
        task_id = task_meta.get("task_id", task_root.name)
        current = {
            "task_id": task_id,
            "source_type": task_meta.get("source", source_type),
            "repo_name": task_meta.get("repo_name", task_root.parent.name),
            "repo_slug": task_meta.get("repo_slug", task_root.parent.name),
            "collection_slug": task_meta.get("collection_slug", task_root.parent.name),
            "bundle_group": task_root.parent.name,
            "status": task_meta.get("status", "enabled"),
            "status_reason": task_meta.get("status_reason", ""),
            "docker_image": runtime.get("docker_image", "light"),
            "needs_reference_repo": bool(runtime.get("needs_reference_repo", False)),
            "reference_repo_name": runtime.get("reference_repo_name", ""),
            "submission_kind": submission.get("kind", "script"),
            "submission_target_file": submission.get("target_file", ""),
            "expected_output_file": expected.get("output_file", ""),
            "context_input_dir": task_root / context.get("input_dir", "context/input"),
            "context_docs_dir": task_root / context.get("docs_dir", "context/docs"),
            "context_groundtruth_dir": task_root / context.get("groundtruth_dir", "context/groundtruth"),
            "tests_dir": task_root / validation.get("tests_dir", "tests"),
            "runner": validation.get("runner", "tests/test.sh"),
            "instruction_path": task_root / "instruction.md",
            "task_root": task_root,
            "evaluation_type": evaluation.get("type", "heuristic"),
            "evaluation_output_kind": evaluation.get("output_kind", ""),
            "evaluation_reference_mode": evaluation.get("reference_mode", "none"),
            "evaluation_reference_relpath": evaluation.get("reference_relpath", ""),
            "skill_scope": skill.get("scope", "task"),
            "default_skill_method": skill.get("default_method", "native"),
            "skill_supported": bool(skill.get("skill_supported", False)),
        }
        previous = tasks.get(task_id)
        if previous is None or (previous.get("status") != "enabled" and current.get("status") == "enabled"):
            tasks[task_id] = current
    return tasks


def get_enabled_tasks(tasks: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {task_id: cfg for task_id, cfg in tasks.items() if cfg.get("status") == "enabled"}


def filter_tasks(tasks: dict[str, dict[str, Any]], task_id: str | None = None, repo: str | None = None, repos: list[str] | None = None, task_ids: list[str] | None = None) -> dict[str, dict[str, Any]]:
    enabled = get_enabled_tasks(tasks)
    if task_ids:
        missing = [tid for tid in task_ids if tid not in enabled]
        if missing:
            blocked = [tid for tid in missing if tid in tasks]
            unknown = [tid for tid in missing if tid not in tasks]
            parts = []
            if blocked:
                parts.append(f"blocked/disabled: {', '.join(blocked[:5])}{' ...' if len(blocked) > 5 else ''}")
            if unknown:
                parts.append(f"unknown: {', '.join(unknown[:5])}{' ...' if len(unknown) > 5 else ''}")
            raise SystemExit(f"[ERROR] --task-ids-file entries not runnable ({len(missing)} total): " + "; ".join(parts))
        return {tid: enabled[tid] for tid in task_ids}
    if task_id:
        if task_id not in enabled:
            if task_id in tasks and tasks[task_id].get("status") != "enabled":
                raise SystemExit(f"[ERROR] Task {task_id} is blocked. {tasks[task_id].get('status_reason', '')}")
            raise SystemExit(f"[ERROR] Task {task_id} not found")
        return {task_id: enabled[task_id]}
    if repo:
        repo_lower = repo.lower()
        filtered = {
            task_id: cfg
            for task_id, cfg in enabled.items()
            if cfg.get("repo_name", "").lower() == repo_lower
            or cfg.get("repo_slug", "").lower() == repo_lower
            or cfg.get("collection_slug", "").lower() == repo_lower
            or cfg.get("bundle_group", "").lower() == repo_lower
        }
        if not filtered:
            raise SystemExit(f"[ERROR] No enabled tasks for repo/package {repo}")
        return filtered
    if repos:
        repo_set = {item.lower() for item in repos if item}
        filtered = {
            task_id: cfg
            for task_id, cfg in enabled.items()
            if cfg.get("repo_name", "").lower() in repo_set
            or cfg.get("repo_slug", "").lower() in repo_set
            or cfg.get("collection_slug", "").lower() in repo_set
            or cfg.get("bundle_group", "").lower() in repo_set
        }
        if not filtered:
            raise SystemExit(f"[ERROR] No enabled tasks for repos/packages: {', '.join(sorted(repo_set))}")
        return filtered
    return enabled


def generated_skill_available(task_cfg: dict[str, Any], skills_root: Path, skill_method: str, model_name: str | None = None, run_id: str | None = None) -> bool:
    base = skill_base_dir(task_cfg, skills_root, skill_method, model_name, run_id)
    return has_skill_package(base)




class TrajectoryBuilder:
    def __init__(self, task_id: str, trial_num: int, model: str):
        self.run_id = f"{task_id}-trial{trial_num:03d}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        self.started_at = datetime.now().isoformat()
        self.task_id = task_id
        self.trial_num = trial_num
        self.model = model
        self.events: list[dict[str, Any]] = []
        self._index = 0

    def add_event(self, phase: str, action: str, status: str, duration_ms: float, payload: dict[str, Any] | None = None) -> None:
        self._index += 1
        event = {
            "index": self._index,
            "timestamp": datetime.now().isoformat(),
            "phase": phase,
            "action": action,
            "status": status,
            "duration_ms": round(duration_ms, 2),
        }
        if payload:
            event["payload"] = payload
        self.events.append(event)

    def build(self, final_metrics: dict[str, Any], artifacts: dict[str, Any]) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "trajectory_kind": TRAJECTORY_KIND,
            "run": {
                "run_id": self.run_id,
                "started_at": self.started_at,
                "ended_at": datetime.now().isoformat(),
                "model": self.model,
                "experiment": "code_repo-skill_evaluation",
            },
            "task": {
                "task_id": self.task_id,
                "trial": self.trial_num,
            },
            "events": self.events,
            "final_metrics": final_metrics,
            "artifacts": artifacts,
        }


def _write_trial_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")



def _write_crash_artifacts(trial_dir: Path, record: dict[str, Any], error_text: str) -> None:
    trial_dir.mkdir(parents=True, exist_ok=True)
    placeholders = {
        "llm_system_prompt.txt": "",
        "llm_user_prompt.txt": "",
        "llm_response.txt": error_text,
        "generated_code.py": "# crash\n",
        "execution_stdout.log": "",
        "execution_stderr.log": error_text,
        "benchmark_result.jsonl": json.dumps({"Process": False, "Result": False, "comments": f"crash: {error_text}"}),
        "trajectory.json": json.dumps({
            "schema_version": SCHEMA_VERSION,
            "trajectory_kind": TRAJECTORY_KIND,
            "run": {"model": "unknown", "experiment": "code_repo-skill_evaluation"},
            "task": {"task_id": record.get("task_id"), "trial": record.get("trial")},
            "events": [],
            "final_metrics": {"overall_pass": False, "error_count": 1},
            "artifacts": {},
        }, indent=2, ensure_ascii=False),
        "trial_record.json": json.dumps(record, indent=2, ensure_ascii=False),
    }
    for name, content in placeholders.items():
        (trial_dir / name).write_text(content, encoding="utf-8")


def _dispatch_trial(
    task_cfg: dict[str, Any],
    trial_num: int,
    skill_method: str,
    skills_root: Path,
    results_dir: Path,
    repos_dir: Path,
    api_env: dict[str, str],
    dry_run: bool,
    model_name: str | None = None,
    run_id: str | None = None,
) -> dict[str, Any]:
    """Select and invoke the appropriate runner for this skill_method."""
    if runner_for(skill_method) == "noskill":
        return run_noskill_trial(
            task_cfg,
            trial_num,
            skill_method,
            skills_root,
            results_dir=results_dir,
            repos_dir=repos_dir,
            api_env=api_env,
            dry_run=dry_run,
        )
    return run_claude_trial(
        task_cfg,
        trial_num,
        skill_method,
        skills_root,
        results_dir=results_dir,
        repos_dir=repos_dir,
        api_env=api_env,
        dry_run=dry_run,
        model_name=model_name,
        run_id=run_id,
    )


def run_task_eval(
    task_cfg: dict[str, Any],
    n_trials: int,
    skill_method: str,
    skills_root: Path,
    api_env: dict[str, str],
    repos_dir: Path,
    dry_run: bool = False,
    early_stop_on_pass: bool = True,
    model_name: str | None = None,
    run_id: str | None = None,
) -> dict[str, Any]:
    task_id = task_cfg["task_id"]
    task_source = source_label(task_cfg.get("source_type"), task_cfg.get("repo_name"))
    runner_name = runner_for(skill_method)
    meta = {
        "task_id": task_id,
        "repo_name": task_cfg.get("repo_name"),
        "repo_slug": task_cfg.get("repo_slug"),
        "collection_slug": task_cfg.get("collection_slug"),
        "source_type": task_cfg.get("source_type"),
        "source": task_source,
        "skill_method": skill_method,
        "runner": runner_name,
        "docker_image": task_cfg.get("docker_image"),
        "skill_available": task_cfg.get("skill_available", False),
        "submission_kind": task_cfg.get("submission_kind"),
        "task_root": str(task_cfg.get("task_root")),
        "created_at": datetime.now().isoformat(),
    }
    task_dir = RESULTS_DIR / task_id
    task_dir.mkdir(parents=True, exist_ok=True)
    _write_trial_json(task_dir / "meta.json", meta)

    summary: dict[str, Any] = {
        "task_id": task_id,
        "repo_name": task_cfg.get("repo_name"),
        "source_type": task_cfg.get("source_type"),
        "source": task_source,
        "skill_method": skill_method,
        "runner": runner_name,
        "n_trials": n_trials,
    }

    executed_results: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []
    early_stopped_after: int | None = None
    for trial_num in range(1, n_trials + 1):
        label = f"[{task_id}] trial {trial_num}/{n_trials}"
        print(f"  ▸ {label} ...", end=" ", flush=True)
        try:
            record = _dispatch_trial(
                task_cfg,
                trial_num,
                skill_method,
                skills_root,
                results_dir=RESULTS_DIR,
                repos_dir=repos_dir,
                api_env=api_env,
                dry_run=dry_run,
                model_name=model_name,
                run_id=run_id,
            )
            status = record.get("status", "unknown")
            icon = "✅" if record.get("pass") else "❌"
            skill_tag = " 🔧" if record.get("skill_triggered") else ""
            print(f"{icon} {status}{skill_tag}")
        except Exception as exc:
            tb_str = traceback.format_exc()
            print(f"💥 CRASH: {exc}")
            record = {
                "task_id": task_id,
                "source": task_source,
                "skill_method": skill_method,
                "trial": trial_num,
                "timestamp": datetime.now().isoformat(),
                "runner": runner_name,
                "status": "crash",
                "pass": False,
                "validation_level": 0,
                "reward": 0.0,
                "validation_errors": [str(exc)],
                "test_summary": None,
                "ctrf_path": None,
                "traceback": tb_str,
            }
            trial_dir = task_dir / f"trial_{trial_num:03d}"
            _write_crash_artifacts(trial_dir, record, str(exc))
        executed_results.append(record)
        results.append(record)
        if early_stop_on_pass and record.get("pass"):
            early_stopped_after = trial_num
            remaining = n_trials - trial_num
            if remaining > 0:
                print(f"    ↪ early stop after pass; skipping {remaining} remaining trial(s)")
                for skipped_trial in range(trial_num + 1, n_trials + 1):
                    results.append(skipped_after_pass_record(task_cfg, skipped_trial))
            break

    summary["trials"] = results
    summary["trials_executed"] = len(executed_results)
    summary["early_stopped_after"] = early_stopped_after
    summary["pass_rate"] = 1.0 if any(item.get("pass") for item in executed_results) else 0.0
    summary["avg_llm_ms"] = mean_metric(executed_results, "llm_latency_ms")
    summary["avg_total_tokens"] = mean_metric(executed_results, "total_tokens")
    summary["skill_trigger_rate"] = mean_bool_metric(executed_results, "skill_triggered")

    _write_trial_json(task_dir / "eval_summary.json", summary)
    return summary


def _verify_results_dir(results_dir: Path) -> None:
    if not results_dir.exists():
        print(f"No results directory found: {results_dir}")
        return
    total = 0
    complete = 0
    issues: list[str] = []
    for task_dir in sorted(results_dir.iterdir()):
        if not task_dir.is_dir():
            continue
        for trial_dir in sorted(task_dir.iterdir()):
            if not trial_dir.is_dir() or not trial_dir.name.startswith("trial_"):
                continue
            total += 1
            missing = [name for name in REQUIRED_TRIAL_FILES if not (trial_dir / name).exists()]
            if missing:
                issues.append(f"  {trial_dir.relative_to(results_dir)}: missing {missing}")
            else:
                complete += 1
    print(f"\n{'=' * 60}")
    print(f"  Results Verification ({results_dir.name})")
    print(f"{'=' * 60}")
    print(f"  Total trials: {total}")
    print(f"  Complete:     {complete}")
    print(f"  Incomplete:   {total - complete}")
    if issues:
        print("\n  Issues:")
        for issue in issues:
            print(issue)
    else:
        print("\n  All trials have complete records.")


def verify_results(results_dir: Path | None = None) -> None:
    target = results_dir or RESULTS_DIR
    if not target.exists():
        print("No results directory found.")
        return
    run_dirs = [path for path in sorted(target.iterdir()) if path.is_dir() and path.name.startswith("results_")]
    if run_dirs:
        for run_dir in run_dirs:
            _verify_results_dir(run_dir)
    else:
        _verify_results_dir(target)


def _build_summary_rows(all_results: list[dict[str, Any]], n_trials: int) -> tuple[list[str], list[list[Any]]]:
    headers = ["task_id", "source", "skill_method"]
    for trial_num in range(1, n_trials + 1):
        headers.append(f"trial_{trial_num}")
    headers.append("pass_rate")
    headers.append("avg_llm_ms")
    headers.append("avg_total_tokens")
    headers.append("skill_trigger_rate")
    rows: list[list[Any]] = []
    for result in all_results:
        row = [result.get("task_id", ""), result.get("source", ""), result.get("skill_method", "")]
        trials = result.get("trials", []) or []
        for trial_num in range(1, n_trials + 1):
            if trial_num - 1 < len(trials):
                rec = trials[trial_num - 1]
                row.append(1 if rec.get("pass") else rec.get("status", "fail"))
            else:
                row.append("")
        row.append(result.get("pass_rate", ""))
        row.append(result.get("avg_llm_ms", ""))
        row.append(result.get("avg_total_tokens", ""))
        row.append(result.get("skill_trigger_rate", ""))
        rows.append(row)
    return headers, rows


def _write_run_summary(all_results: list[dict[str, Any]], n_trials: int, results_dir: Path) -> None:
    headers, rows = _build_summary_rows(all_results, n_trials)
    xlsx_path = results_dir / "run_summary.xlsx"
    try:
        import openpyxl
    except ImportError:
        csv_path = results_dir / "run_summary.csv"
        with open(csv_path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(headers)
            writer.writerows(rows)
        print(f"\n  Run summary saved to: {csv_path}")
        return
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "summary"
    ws.append(headers)
    for row in rows:
        ws.append(row)
    ws.freeze_panes = "A2"
    wb.save(xlsx_path)
    print(f"\n  Run summary saved to: {xlsx_path}")


def _write_source_summary(all_results: list[dict[str, Any]], results_dir: Path) -> None:
    source_stats: dict[tuple[str, str], list[float]] = {}
    for result in all_results:
        source = result.get("source", "")
        skill_method = result.get("skill_method", "")
        if not source:
            continue
        key = (source, skill_method)
        source_stats.setdefault(key, [])
        if "pass_rate" in result:
            source_stats[key].append(float(result.get("pass_rate", 0.0)))
    headers = ["source", "skill_method", "avg_pass_rate"]
    rows = []
    for (source, skill_method) in sorted(source_stats.keys()):
        values = source_stats[(source, skill_method)]
        avg = sum(values) / len(values) if values else 0.0
        rows.append([source, skill_method, avg])
    csv_path = results_dir / "each_source_summary.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        writer.writerows(rows)
    print(f"\n  Source summary saved to: {csv_path}")


def generate_full_report(all_results: list[dict[str, Any]]) -> None:
    report_path = RESULTS_DIR / "full_results.json"
    report_path.write_text(json.dumps(all_results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n  Full results saved to: {report_path}")
    print(f"\n{'=' * 90}")
    header = ["Task", "Source", "Method", "pass_rate"]
    print("  " + " | ".join(f"{col:<20}" for col in header))
    print(f"  {'-' * 88}")
    for result in all_results:
        row = [
            result.get("task_id", ""),
            result.get("source", ""),
            result.get("skill_method", ""),
            f"{result.get('pass_rate', 0.0):.0%}" if "pass_rate" in result else "-",
        ]
        print("  " + " | ".join(f"{col:<20}" for col in row))
    print(f"{'=' * 90}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate standardized skill_evaluation benchmark bundles")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--task-id", type=str, help="Run a single task")
    group.add_argument("--repo", type=str, help="Run all tasks for a repo/package")
    group.add_argument("--repos", type=str, help="Run all tasks for multiple repos/packages")
    group.add_argument("--all", action="store_true", help="Run all enabled skill_evaluation bundles")
    group.add_argument("--task-ids-file", type=str, help="File with one task_id per line (enabled tasks only)")
    group.add_argument("--verify-results", action="store_true", help="Verify existing result directories")
    parser.add_argument("--source", choices=["code_repo", "code_doc", "domain_knowledge_doc", "all"], default="all", help="Filter skill_evaluation bundles by source")
    parser.add_argument("--trials", type=int, default=3, help="Number of trials")
    parser.add_argument("--skill-method", default="native", help="Which generated_skills/<method>/ tree to use")
    parser.add_argument("--dry-run", action="store_true", help="Skip LLM calls and create placeholder results")
    parser.add_argument("--no-early-stop", action="store_true", help="Disable early stop; run all trials even after a pass")
    parser.add_argument("--max-parallel", type=int, default=20, help="Max parallel tasks")
    parser.add_argument("--eval-source", type=str, default="skill_evaluation", help="Compatibility flag; skill_evaluation is the active source")
    parser.add_argument("--config", type=str, help="Path to runtime config yaml")
    parser.add_argument("--model-name", type=str, help="Model name for skill lookup and results directory")
    parser.add_argument("--run-id", type=str, help="Specific run id subdirectory under model (default: auto-pick latest, or fall back to legacy layout)")
    args = parser.parse_args()

    runtime_cfg = load_runtime_config(args.config)
    global SKILL_EVALUATION_DIR, GENERATED_SKILLS_DIR, RESULTS_BASE_DIR, RESULTS_DIR, REPOS_DIR, MODEL_NAME, RUN_ID
    SKILL_EVALUATION_DIR = runtime_cfg.skill_evaluation_dir
    GENERATED_SKILLS_DIR = runtime_cfg.generated_skills_dir
    RESULTS_BASE_DIR = runtime_cfg.results_dir
    RESULTS_DIR = RESULTS_BASE_DIR
    REPOS_DIR = runtime_cfg.repos_dir
    MODEL_NAME = args.model_name
    RUN_ID = args.run_id

    if args.verify_results:
        verify_results(RESULTS_BASE_DIR)
        return

    if args.eval_source not in {"skill_evaluation", "generated"}:
        raise SystemExit(f"[ERROR] Unsupported eval source: {args.eval_source}")

    source_filter = args.source
    if args.eval_source == "generated" and source_filter == "all":
        source_filter = "code_repo"

    tasks = load_skill_evaluation(SKILL_EVALUATION_DIR, source_filter=source_filter)
    if not tasks:
        raise SystemExit(f"[ERROR] No skill_evaluation bundles found under {SKILL_EVALUATION_DIR}")

    repo_list = [item.strip() for item in args.repos.split(",") if item.strip()] if args.repos else None
    task_ids_list: list[str] | None = None
    if args.task_ids_file:
        task_ids_list = []
        for line in Path(args.task_ids_file).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                task_ids_list.append(line)
        if not task_ids_list:
            raise SystemExit(f"[ERROR] --task-ids-file {args.task_ids_file} contains no task ids")
    selected = filter_tasks(tasks, task_id=args.task_id, repo=args.repo, repos=repo_list, task_ids=task_ids_list)

    resolved_selected: dict[str, dict[str, Any]] = {}
    for task_id, cfg in selected.items():
        cfg = dict(cfg)
        cfg["skill_available"] = generated_skill_available(cfg, GENERATED_SKILLS_DIR, args.skill_method, MODEL_NAME, RUN_ID)
        resolved_selected[task_id] = cfg
    selected = resolved_selected

    RESULTS_DIR = _create_run_results_dir(RESULTS_BASE_DIR, method=args.skill_method, model_name=MODEL_NAME)

    runner_name = runner_for(args.skill_method)
    runner_label = "Direct LLM (noskill)" if runner_name == "noskill" else "Claude Code CLI"
    print(f"\nSkill Evaluation ({runner_label} runner)")
    print(f"  Skill evaluation root: {SKILL_EVALUATION_DIR}")
    print(f"  Generated skills root: {GENERATED_SKILLS_DIR}")
    print(f"  Skill method:          {args.skill_method}")
    print(f"  Model name:            {MODEL_NAME or '(not specified)'}")
    print(f"  Run id:                {RUN_ID or '(auto/latest)'}")
    print(f"  Runner backend:        {runner_name}")
    print(f"  Tasks: {len(selected)} | Trials: {args.trials}")
    print(f"  Source filter:         {source_filter}")
    print(f"  Dry run:               {args.dry_run}")
    print(f"  Early stop on pass:    {not args.no_early_stop}")
    print(f"  Results:               {RESULTS_DIR}")
    print(f"  Max parallel:          {args.max_parallel}")

    api_env: dict[str, str] = {}
    if not args.dry_run:
        if runner_name == "noskill":
            api_env = load_api_config(runtime_cfg)
        else:
            api_env = load_claude_api_config(runtime_cfg)

    # Clean up orphaned containers from previous runs.
    # Skip this in dry-run mode so local smoke tests do not require Docker.
    if not args.dry_run:
        cleanup_orphaned_containers()

    def _worker(item: tuple[str, dict[str, Any]]) -> dict[str, Any]:
        _, task_cfg = item
        return run_task_eval(
            task_cfg,
            n_trials=args.trials,
            skill_method=args.skill_method,
            skills_root=GENERATED_SKILLS_DIR,
            api_env=api_env,
            repos_dir=REPOS_DIR,
            dry_run=args.dry_run,
            early_stop_on_pass=not args.no_early_stop,
            model_name=MODEL_NAME,
            run_id=RUN_ID,
        )

    items = sorted(selected.items())
    if args.max_parallel <= 1:
        all_results = [_worker(item) for item in items]
    else:
        all_results = parallel_map(items, _worker, args.max_parallel)

    generate_full_report(all_results)
    _write_run_summary(all_results, args.trials, RESULTS_DIR)
    _write_source_summary(all_results, RESULTS_DIR)
    verify_results(RESULTS_DIR)


if __name__ == "__main__":
    main()
