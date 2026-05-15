#!/usr/bin/env python3
"""Main benchmark pipeline.

This pipeline starts from raw task roots that already exist:
- repo_tasks/
- doc_tasks/
- domain_knowledge_doc/

It runs the standard benchmark chain:
build_data_source -> baseline/<method> -> generated_skills -> skill_evaluation -> run_eval
"""

from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_DIR = REPO_ROOT / "scripts"
BASELINE_DIR = REPO_ROOT / "baseline"
DOCKER_WORKSPACE = "/workspace"

sys.path.insert(0, str(EVAL_DIR))
from generated_skills_layout import get_run_id  # noqa: E402


def resolve_pipeline_run_id(args: argparse.Namespace) -> str | None:
    """Resolve the run id for this pipeline invocation.

    Eval-only runs should not manufacture a fresh run id; omitting ``--run-id``
    lets run_eval pick the latest generated skill directory for the model.
    """
    if args.run_id:
        return get_run_id(args.run_id)

    env_run_id = os.environ.get("REPO2SKILL_RUN_ID", "").strip()
    env_auto = os.environ.get("REPO2SKILL_RUN_ID_AUTO", "").strip() == "1"
    if env_run_id and not (args.skip_generate_skills and env_auto):
        return env_run_id
    if args.skip_generate_skills:
        return None
    return get_run_id(None)


def _run(cmd: list[str], dry_run: bool) -> int:
    pretty = " ".join(shlex.quote(x) for x in cmd)
    print(f"[pipeline] {pretty}")
    if dry_run:
        return 0
    return subprocess.run(cmd, cwd=str(REPO_ROOT)).returncode


def baseline_script(method: str) -> Path:
    return BASELINE_DIR / method / "generate_skill.py"


def script_supports_flag(script_path: Path, flag: str) -> bool:
    try:
        text = script_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False
    return flag in text


def _container_path_for(path_value: str, mounts: list[tuple[Path, str, bool]], label: str) -> str:
    """Return a container path for a host path, adding a mount if it is outside the repo."""
    host_path = Path(path_value).expanduser().resolve()
    repo_root = REPO_ROOT.resolve()
    try:
        rel = host_path.relative_to(repo_root)
    except ValueError:
        mount_path = f"/mnt/code_repo_{label}"
        mounts.append((host_path, mount_path, True))
        return mount_path
    return f"{DOCKER_WORKSPACE}/{rel.as_posix()}"


def _container_file_path_for(path_value: str, mounts: list[tuple[Path, str, bool]], label: str) -> str:
    """Return a container path for a host file, mounting its parent if outside the repo."""
    host_path = Path(path_value).expanduser().resolve()
    repo_root = REPO_ROOT.resolve()
    try:
        rel = host_path.relative_to(repo_root)
    except ValueError:
        mount_path = f"/mnt/code_repo_{label}"
        mounts.append((host_path.parent, mount_path, True))
        return f"{mount_path}/{host_path.name}"
    return f"{DOCKER_WORKSPACE}/{rel.as_posix()}"


def _evoskill_docker_command(base_cmd: list[str], *, docker_image: str) -> list[str]:
    """Wrap the normal evoskill generate command so it executes inside Docker."""
    mounts: list[tuple[Path, str, bool]] = []
    container_cmd = list(base_cmd)
    if container_cmd and Path(container_cmd[0]).name.startswith("python"):
        container_cmd[0] = "python"

    translated_cmd: list[str] = []
    idx = 0
    while idx < len(container_cmd):
        token = container_cmd[idx]
        if token == "--trajectory-dir" and idx + 1 < len(container_cmd):
            translated_cmd.extend([token, _container_path_for(container_cmd[idx + 1], mounts, "trajectory_dir")])
            idx += 2
            continue
        if token == "--trajectory-json" and idx + 1 < len(container_cmd):
            translated_cmd.extend([token, _container_file_path_for(container_cmd[idx + 1], mounts, f"trajectory_json_{idx}")])
            idx += 2
            continue
        if token == "--config" and idx + 1 < len(container_cmd):
            translated_cmd.extend([token, _container_file_path_for(container_cmd[idx + 1], mounts, "config")])
            idx += 2
            continue
        if token.endswith(".py"):
            translated_cmd.append(_container_file_path_for(token, mounts, f"script_{idx}"))
            idx += 1
            continue
        translated_cmd.append(token)
        idx += 1

    docker_cmd = [
        "docker",
        "run",
        "--rm",
        "-v",
        f"{REPO_ROOT.resolve()}:{DOCKER_WORKSPACE}",
        "-w",
        DOCKER_WORKSPACE,
        "-e",
        "NO_PROXY=127.0.0.1,localhost",
        "-e",
        "no_proxy=127.0.0.1,localhost",
    ]
    for key in (
        "REPO2SKILL_BASE_URL",
        "REPO2SKILL_API_KEY",
        "REPO2SKILL_MODEL",
        "REPO2SKILL_PROXY_PORT",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "http_proxy",
        "https_proxy",
    ):
        if os.environ.get(key):
            docker_cmd.extend(["-e", key])
    for host_path, container_path, readonly in mounts:
        suffix = ":ro" if readonly else ""
        docker_cmd.extend(["-v", f"{host_path}:{container_path}{suffix}"])
    docker_cmd.append(docker_image)
    docker_cmd.extend(translated_cmd)
    return docker_cmd


def _load_task_ids_file(path: str) -> list[str]:
    """Read a text file with one task_id per line (blank lines / # comments ignored)."""
    ids: list[str] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            ids.append(line)
    if not ids:
        raise SystemExit(f"[ERROR] --task-ids-file {path} contains no task ids")
    return ids


def selector_batches(args: argparse.Namespace) -> list[list[str]]:
    if getattr(args, "task_ids_file", None):
        return [["--task-id", tid] for tid in _load_task_ids_file(args.task_ids_file)]
    if args.task_id:
        return [["--task-id", args.task_id]]
    if args.repo:
        return [["--repo", args.repo]]
    if args.repos:
        repos = [item.strip() for item in args.repos.split(",") if item.strip()]
        if not repos:
            raise SystemExit("[ERROR] Empty --repos selector")
        return [["--repo", repo] for repo in repos]
    return [["--all"]]


def eval_selector(args: argparse.Namespace) -> list[str]:
    if getattr(args, "task_ids_file", None):
        return ["--task-ids-file", args.task_ids_file]
    if args.task_id:
        return ["--task-id", args.task_id]
    if args.repo:
        return ["--repo", args.repo]
    if args.repos:
        repos = ",".join(item.strip() for item in args.repos.split(",") if item.strip())
        if not repos:
            raise SystemExit("[ERROR] Empty --repos selector")
        return ["--repos", repos]
    return ["--all"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the main benchmark pipeline from data_source to run_eval")
    selector = parser.add_mutually_exclusive_group(required=True)
    selector.add_argument("--task-id", help="Run a single task")
    selector.add_argument("--repo", help="Run all tasks for one repo/package")
    selector.add_argument("--repos", help="Run all tasks for multiple repos/packages, comma-separated")
    selector.add_argument("--all", action="store_true", help="Run all matching tasks")
    selector.add_argument("--task-ids-file", help="File with one task_id per line (only enabled tasks)")
    parser.add_argument("--source", choices=["code_repo", "code_doc", "domain_knowledge_doc", "all"], default="all")
    parser.add_argument("--skill-method", required=True, nargs="+", help="baseline/<method>/generate_skill.py and generated_skills/<method>/  (accepts multiple methods)")
    parser.add_argument("--trials", type=int, default=1, help="Trials for run_eval")
    parser.add_argument("--max-parallel", type=int, default=20, help="Max parallel work for supported stages")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing outputs where supported")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without executing mutating steps")
    parser.add_argument(
        "--trajectory-json",
        action="append",
        default=[],
        help="Optional trajectory JSON input for baselines that support it (repeatable)",
    )
    parser.add_argument(
        "--trajectory-dir",
        help="Optional trajectory directory for baselines that support it",
    )
    parser.add_argument("--skip-build-data-source", action="store_true", default=True)
    parser.add_argument("--skip-generate-skills", action="store_true")
    parser.add_argument("--skip-convert", action="store_true", default=True)
    parser.add_argument("--skip-eval", action="store_true")
    parser.add_argument("--evoskill-docker-image", default="gittaskbench-claude-light:v1", help="Docker image used for evoskill skill generation")
    parser.add_argument("--model-name", help="Model name for output directory and skill lookup (default: from API config)")
    parser.add_argument("--run-id", help="Run id subdirectory under model. Generate stages default to REPO2SKILL_RUN_ID or a timestamp; eval-only stages default to latest available for the model unless a run id is explicit.")
    parser.add_argument("--enhance-level", type=int, help="Passed through to baselines that support it (e.g. skillseekers 0-3)")
    parser.add_argument("--no-reuse", action="store_true", help="Passed through to skillseekers: skip pre-existing output reuse, always call CLI")
    parser.add_argument("--scope", choices=["task", "agnostic"], default="task",
                        help="'task' = per-task skill (default); 'agnostic' = one skill per collection")
    args = parser.parse_args()

    run_id = resolve_pipeline_run_id(args)
    print(f"[pipeline] run_id: {run_id or '(auto/latest for eval)'}")
    methods = args.skill_method
    stage_selectors = selector_batches(args)
    run_eval_selector = eval_selector(args)

    # Validate all methods up front before running anything.
    for method in methods:
        use_noskill = method in ("noskill", "noskill_claude")
        if not use_noskill:
            ms = baseline_script(method)
            if not ms.exists():
                raise SystemExit(f"[ERROR] Missing baseline script: {ms}")
            if method == "origin_good_skill" and args.source != "code_repo":
                raise SystemExit(f"[ERROR] {method} currently supports only --source code_repo")

    # build_data_source is method-independent, run once.
    if not args.skip_build_data_source:
        for selector_args in stage_selectors:
            cmd = [sys.executable, "scripts/build_data_source.py", "--source", args.source, *selector_args]
            if args.overwrite:
                cmd.append("--overwrite")
            if args.dry_run:
                cmd.append("--dry-run")
            if _run(cmd, args.dry_run) != 0:
                return 1

    # convert_task_structure is method-independent, run once.
    if not args.skip_convert:
        for selector_args in stage_selectors:
            cmd = [sys.executable, "scripts/convert_task_structure.py", "--source", args.source, *selector_args]
            if args.overwrite:
                cmd.append("--overwrite")
            if args.dry_run:
                cmd.append("--dry-run")
            if _run(cmd, args.dry_run) != 0:
                return 1

    # Per-method: generate_skills + run_eval.
    for method in methods:
        print(f"\n[pipeline] ===== method: {method} =====")
        use_noskill = method in ("noskill", "noskill_claude")
        method_script = baseline_script(method)
        baseline_has_max_parallel = (not use_noskill) and script_supports_flag(method_script, "--max-parallel")
        baseline_has_trajectory_json = (not use_noskill) and script_supports_flag(method_script, "--trajectory-json")
        baseline_has_trajectory_dir = (not use_noskill) and script_supports_flag(method_script, "--trajectory-dir")
        baseline_has_enhance_level = (not use_noskill) and script_supports_flag(method_script, "--enhance-level")
        baseline_has_no_reuse = (not use_noskill) and script_supports_flag(method_script, "--no-reuse")
        baseline_has_model_name = (not use_noskill) and script_supports_flag(method_script, "--model-name")
        baseline_has_run_id = (not use_noskill) and script_supports_flag(method_script, "--run-id")
        baseline_has_scope = (not use_noskill) and script_supports_flag(method_script, "--scope")

        if use_noskill:
            print(f"[pipeline] skip generate-skills for noskill (direct LLM evaluation)")
        elif not args.skip_generate_skills and args.scope == "agnostic" and baseline_has_scope:
            cmd = [sys.executable, str(method_script), "--source", args.source, "--all", "--scope", "agnostic"]
            if args.overwrite:
                cmd.append("--overwrite")
            if args.dry_run:
                cmd.append("--dry-run")
            if args.model_name and baseline_has_model_name:
                cmd.extend(["--model-name", args.model_name])
            if baseline_has_run_id and run_id:
                cmd.extend(["--run-id", run_id])
            if baseline_has_max_parallel:
                cmd.extend(["--max-parallel", str(args.max_parallel)])
            if baseline_has_enhance_level and args.enhance_level is not None:
                cmd.extend(["--enhance-level", str(args.enhance_level)])
            if _run(cmd, args.dry_run) != 0:
                return 1
        elif not args.skip_generate_skills:
            use_parallel = getattr(args, "task_ids_file", None) and args.max_parallel > 1

            if use_parallel:
                # Parallel generate-skills for --task-ids-file mode
                def _run_one_generate(selector_args: list[str]) -> tuple[str, int]:
                    cmd = [sys.executable, str(method_script), "--source", args.source, *selector_args]
                    if args.overwrite:
                        cmd.append("--overwrite")
                    if args.model_name and baseline_has_model_name:
                        cmd.extend(["--model-name", args.model_name])
                    if baseline_has_run_id and run_id:
                        cmd.extend(["--run-id", run_id])
                    if baseline_has_trajectory_json:
                        for path in args.trajectory_json:
                            cmd.extend(["--trajectory-json", path])
                        # Derive per-task trajectory-json from trajectory-dir
                        if args.trajectory_dir and not args.trajectory_json:
                            tid_local = selector_args[-1]
                            for traj in sorted(Path(args.trajectory_dir).glob(f"{tid_local}/trial_*/trajectory.json")):
                                cmd.extend(["--trajectory-json", str(traj)])
                                break  # evoskill takes a single path
                    if baseline_has_trajectory_dir and args.trajectory_dir:
                        cmd.extend(["--trajectory-dir", args.trajectory_dir])
                    if baseline_has_enhance_level and args.enhance_level is not None:
                        cmd.extend(["--enhance-level", str(args.enhance_level)])
                    if baseline_has_no_reuse and getattr(args, "no_reuse", False):
                        cmd.append("--no-reuse")
                    if args.dry_run:
                        cmd.append("--dry-run")
                    tid = selector_args[-1]  # --task-id <tid>
                    if args.dry_run:
                        print("[pipeline] " + " ".join(shlex.quote(x) for x in cmd))
                        return tid, 0
                    rc = subprocess.run(cmd, cwd=str(REPO_ROOT),
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT).returncode
                    return tid, rc

                print(f"[pipeline] generate-skills parallel ({args.max_parallel} workers, {len(stage_selectors)} tasks)")
                ok = err = 0
                with ThreadPoolExecutor(max_workers=args.max_parallel) as pool:
                    futures = {pool.submit(_run_one_generate, sa): sa for sa in stage_selectors}
                    for future in as_completed(futures):
                        tid, rc = future.result()
                        if rc == 0:
                            ok += 1
                            print(f"[pipeline]   ok  {tid} ({ok+err}/{len(stage_selectors)})")
                        else:
                            err += 1
                            print(f"[pipeline]   FAIL {tid} rc={rc} ({ok+err}/{len(stage_selectors)})")
                print(f"[pipeline] generate-skills done: {ok} ok, {err} errors")
            else:
                # Sequential (original behavior)
                for selector_args in stage_selectors:
                    cmd = [sys.executable, str(method_script), "--source", args.source, *selector_args]
                    if args.overwrite:
                        cmd.append("--overwrite")
                    if args.dry_run:
                        cmd.append("--dry-run")
                    if baseline_has_max_parallel:
                        cmd.extend(["--max-parallel", str(args.max_parallel)])
                    if baseline_has_trajectory_json:
                        for path in args.trajectory_json:
                            cmd.extend(["--trajectory-json", path])
                        # Derive per-task trajectory-json from trajectory-dir
                        if args.trajectory_dir and not args.trajectory_json and selector_args[:1] == ["--task-id"]:
                            tid_local = selector_args[-1]
                            for traj in sorted(Path(args.trajectory_dir).glob(f"{tid_local}/trial_*/trajectory.json")):
                                cmd.extend(["--trajectory-json", str(traj)])
                                break
                    if baseline_has_trajectory_dir and args.trajectory_dir:
                        cmd.extend(["--trajectory-dir", args.trajectory_dir])
                    if baseline_has_enhance_level and args.enhance_level is not None:
                        cmd.extend(["--enhance-level", str(args.enhance_level)])
                    if baseline_has_no_reuse and getattr(args, "no_reuse", False):
                        cmd.append("--no-reuse")
                    if args.model_name and baseline_has_model_name:
                        cmd.extend(["--model-name", args.model_name])
                    if baseline_has_run_id and run_id:
                        cmd.extend(["--run-id", run_id])
                    if _run(cmd, args.dry_run) != 0:
                        return 1

        if not args.skip_eval:
            cmd = [
                sys.executable,
                "scripts/run_eval.py",
                "--source",
                args.source,
                "--skill-method",
                method,
                "--trials",
                str(args.trials),
                "--max-parallel",
                str(args.max_parallel),
                *run_eval_selector,
            ]
            if args.dry_run:
                cmd.append("--dry-run")
            if args.model_name:
                cmd.extend(["--model-name", args.model_name])
            if run_id:
                cmd.extend(["--run-id", run_id])
            if _run(cmd, args.dry_run) != 0:
                return 1

    print("[pipeline] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
