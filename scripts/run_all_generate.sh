#!/usr/bin/env bash
# ==============================================================================
# run_all_generate.sh — Generate skills for all baseline methods (no eval)
#
# Generates SKILL.md for: naive_prompt, SkillNet-main, skill-creator-v2,
# evoskill, skillseekers. If evoskill is selected and no noskill trajectories
# exist, noskill eval is run automatically to produce them.
#
# USAGE:
#   bash run_all_generate.sh [OPTIONS]
#
# OPTIONS:
#   --max-parallel N   Parallel workers (default: 20)
#   --model-name NAME  Output subdirectory (default: $REPO2SKILL_MODEL)
#   --run-id ID        Output run id (default: timestamp, shared by REPO2SKILL_RUN_ID)
#   --skip-noskill     Skip noskill trajectory collection for evoskill
#   --only METHOD      Generate only this method (can repeat)
#   --dry-run          Print commands without executing
#   --help             Show this help
# ==============================================================================
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/_common.sh"
parse_common_args "$@"
common_init

log "=========================================="
log "  Skill Generation"
log "=========================================="

# ── naive_prompt ─────────────────────────────────────────────────────────────
if should_run "naive_prompt"; then
    log "=== Generate: naive_prompt ==="
    run $PIPELINE \
        --task-ids-file "$TASK_IDS_FILE" \
        --source all \
        --skill-method naive_prompt \
        --max-parallel "$MAX_PARALLEL" \
        --model-name "$MODEL_NAME" \
        --skip-build-data-source \
        --skip-convert \
        --skip-eval \
        $( [[ "$DRY_RUN" == true ]] && echo "--dry-run" )
fi

# ── SkillNet-main ────────────────────────────────────────────────────────────
if should_run "SkillNet-main"; then
    log "=== Generate: SkillNet-main ==="
    run $PIPELINE \
        --task-ids-file "$TASK_IDS_FILE" \
        --source all \
        --skill-method SkillNet-main \
        --max-parallel "$MAX_PARALLEL" \
        --model-name "$MODEL_NAME" \
        --skip-build-data-source \
        --skip-convert \
        --skip-eval \
        $( [[ "$DRY_RUN" == true ]] && echo "--dry-run" )
fi

# ── skill-creator-v2 ────────────────────────────────────────────────────────
if should_run "skill-creator-v2"; then
    log "=== Generate: skill-creator-v2 ==="
    run $PIPELINE \
        --task-ids-file "$TASK_IDS_FILE" \
        --source all \
        --skill-method skill-creator-v2 \
        --max-parallel "$MAX_PARALLEL" \
        --model-name "$MODEL_NAME" \
        --skip-build-data-source \
        --skip-convert \
        --skip-eval \
        $( [[ "$DRY_RUN" == true ]] && echo "--dry-run" )
fi

# ── evoskill (requires noskill trajectories) ─────────────────────────────────
if should_run "evoskill"; then
    NOSKILL_RESULTS_DIR=$(ls -dt results/results_noskill_"${MODEL_NAME}"_* 2>/dev/null | grep -v merged | head -1 || echo "")

    if [[ -z "$NOSKILL_RESULTS_DIR" && "$SKIP_NOSKILL" == false ]]; then
        log "=== Running noskill eval to produce evoskill trajectories ==="
        run $PIPELINE \
            --task-ids-file "$TASK_IDS_FILE" \
            --source all \
            --skill-method noskill \
            --trials 1 \
            --max-parallel "$MAX_PARALLEL" \
            --model-name "$MODEL_NAME" \
            --skip-build-data-source \
            --skip-convert \
            $( [[ "$DRY_RUN" == true ]] && echo "--dry-run" )
        NOSKILL_RESULTS_DIR=$(ls -dt results/results_noskill_"${MODEL_NAME}"_* 2>/dev/null | grep -v merged | head -1 || echo "")
    fi

    EVOSKILL_TRAJ_DIR=""
    if [[ -n "$NOSKILL_RESULTS_DIR" ]]; then
        log "=== Preparing evoskill trajectories from $NOSKILL_RESULTS_DIR ==="
        EVOSKILL_TRAJ_DIR="$(mktemp -d "${TMPDIR:-/tmp}/evoskill_traj_XXXXXX")"
        python3 - "$NOSKILL_RESULTS_DIR" "$EVOSKILL_TRAJ_DIR" <<'PYEOF'
import pathlib, sys
src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
created = 0
for task_dir in sorted(src.iterdir()):
    if not task_dir.is_dir():
        continue
    candidates = sorted(task_dir.glob("trial_*/trajectory.json"))
    if not candidates and (task_dir / "without_skill").exists():
        candidates = sorted((task_dir / "without_skill").glob("trial_*/trajectory.json"))
    for traj in candidates:
        dest = dst / task_dir.name / traj.parent.name / "trajectory.json"
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            dest.write_bytes(traj.read_bytes())
        created += 1
print(f"[ok] {created} trajectory files → {dst}")
PYEOF
    fi

    if [[ -n "$EVOSKILL_TRAJ_DIR" ]]; then
        log "=== Generate: evoskill ==="
        run $PIPELINE \
            --task-ids-file "$TASK_IDS_FILE" \
            --source all \
            --skill-method evoskill \
            --max-parallel "$MAX_PARALLEL" \
            --model-name "$MODEL_NAME" \
            --trajectory-dir "$EVOSKILL_TRAJ_DIR" \
            --skip-build-data-source \
            --skip-convert \
            --skip-eval \
            $( [[ "$DRY_RUN" == true ]] && echo "--dry-run" )
    else
        log "[WARN] Skipping evoskill: no noskill trajectories available"
    fi
fi

# ── skillseekers ─────────────────────────────────────────────────────────────
if should_run "skillseekers"; then
    log "=== Generate: skillseekers ==="
    export ANTHROPIC_BASE_URL="http://127.0.0.1:4000"
    export ANTHROPIC_API_KEY="dummy-for-proxy"
    run $PIPELINE \
        --task-ids-file "$TASK_IDS_FILE" \
        --source all \
        --skill-method skillseekers \
        --max-parallel "$MAX_PARALLEL" \
        --model-name "$MODEL_NAME" \
        --enhance-level "${SKILLSEEKERS_ENHANCE_LEVEL:-2}" \
        --skip-build-data-source \
        --skip-convert \
        --skip-eval \
        $( [[ "$DRY_RUN" == true ]] && echo "--dry-run" )
fi

log "=== Generation complete ==="
rm -f "$TASK_IDS_FILE"
