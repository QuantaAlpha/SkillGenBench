#!/usr/bin/env bash
# ==============================================================================
# run_all_eval.sh — Evaluate all baseline methods (assumes skills already generated)
#
# Runs evaluation for: noskill, naive_prompt, SkillNet-main, skill-creator-v2,
# evoskill, skillseekers. Exports per-model summary at the end.
#
# USAGE:
#   bash run_all_eval.sh [OPTIONS]
#
# OPTIONS:
#   --max-parallel N   Parallel eval workers (default: 20)
#   --model-name NAME  Model output subdirectory (default: $REPO2SKILL_MODEL)
#   --run-id ID        Specific generated_skills run id; default is latest for model
#   --trials N         Eval trials per task (default: 3)
#   --skip-noskill     Skip noskill + naive_prompt eval
#   --only METHOD      Evaluate only this method (can repeat)
#   --dry-run          Print commands without executing
#   --help             Show this help
# ==============================================================================
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/_common.sh"
parse_common_args "$@"
common_init

log "=========================================="
log "  Evaluation (trials=$TRIALS)"
log "=========================================="

ALL_METHODS=(noskill naive_prompt SkillNet-main skill-creator-v2 evoskill skillseekers)

# ── Locate evoskill trajectory dir ───────────────────────────────────────────
EVOSKILL_TRAJ_DIR=""
if should_run "evoskill"; then
    NOSKILL_RESULTS_DIR=$(ls -dt results/results_noskill_"${MODEL_NAME}"_* 2>/dev/null | grep -v merged | head -1 || echo "")
    if [[ -n "$NOSKILL_RESULTS_DIR" ]]; then
        EVOSKILL_TRAJ_DIR="$NOSKILL_RESULTS_DIR"
    fi
fi

# ── Evaluate each method ─────────────────────────────────────────────────────
for method in "${ALL_METHODS[@]}"; do
    if [[ "$SKIP_NOSKILL" == true ]] && [[ "$method" == "noskill" || "$method" == "naive_prompt" ]]; then
        continue
    fi
    if ! should_run "$method"; then continue; fi

    log "=== Eval: $method ==="
    EXTRA_ARGS=()
    if [[ "$method" == "evoskill" && -n "$EVOSKILL_TRAJ_DIR" ]]; then
        EXTRA_ARGS+=(--trajectory-dir "$EVOSKILL_TRAJ_DIR")
    fi
    if [[ "$method" == "skillseekers" ]]; then
        EXTRA_ARGS+=(--enhance-level "${SKILLSEEKERS_ENHANCE_LEVEL:-2}")
    fi

    run $PIPELINE \
        --task-ids-file "$TASK_IDS_FILE" \
        --source all \
        --skill-method "$method" \
        --trials "$TRIALS" \
        --max-parallel "$MAX_PARALLEL" \
        --model-name "$MODEL_NAME" \
        --skip-build-data-source \
        --skip-convert \
        --skip-generate-skills \
        "${EXTRA_ARGS[@]+"${EXTRA_ARGS[@]}"}" \
        $( [[ "$DRY_RUN" == true ]] && echo "--dry-run" )
done

# ── Export summary ───────────────────────────────────────────────────────────
log "=== Export model summary ==="
if [[ "$DRY_RUN" == true ]]; then
    log "RUN: python3 scripts/export_model_summary.py --model-name $MODEL_NAME"
else
    if python3 scripts/export_model_summary.py --model-name "$MODEL_NAME"; then
        log "[ok] Wrote results/model_summary_${MODEL_NAME}.csv"
    else
        log "[WARN] Failed to export model summary"
    fi
fi

log "=== Evaluation complete ==="
log "Results: results/"
log "Summary: python3 scripts/export_model_summary.py --model-name \"$MODEL_NAME\""
rm -f "$TASK_IDS_FILE"
