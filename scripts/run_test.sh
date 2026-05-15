#!/usr/bin/env bash
# ==============================================================================
# run_test.sh — Quick smoke test: 3 tasks × 6 methods + SKILL.md format check
#
# Picks one enabled task from each source (code_repo, code_doc, domain_knowledge_doc)
# and runs all 6 baseline methods on each to verify the pipeline works
# end-to-end before launching the full run_all_baselines.sh.
#
# Methods tested: noskill, naive_prompt, SkillNet-main, skillseekers,
#                 evoskill, skill-creator-v2
#
# USAGE:
#   export REPO2SKILL_BASE_URL="https://api.minimax.chat/v1"
#   export REPO2SKILL_API_KEY="sk-your-key-here"
#   export REPO2SKILL_MODEL="MiniMax-M2.7"
#   bash run_test.sh [--task-id <task_id>] [--task-id <task_id2>] ...
#
# OPTIONS:
#   --task-id ID   Override test tasks (repeatable; default: 1 per source)
#   --help         Show this help
# ==============================================================================
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

TASK_IDS=()

while [[ $# -gt 0 ]]; do
    case "$1" in
        --task-id) TASK_IDS+=("$2"); shift 2 ;;
        --help|-h) head -22 "$0"; exit 0 ;;
        *) echo "[ERROR] Unknown option: $1"; exit 1 ;;
    esac
done

# ── validate API config ─────────────────────────────────────────────────────
if [[ -z "${REPO2SKILL_BASE_URL:-}" || -z "${REPO2SKILL_API_KEY:-}" || -z "${REPO2SKILL_MODEL:-}" ]]; then
    if [[ -f "$SCRIPT_DIR/API_Key.py" ]]; then
        eval "$(python3 - <<'PYEOF'
import importlib.util, pathlib
spec = importlib.util.spec_from_file_location("api_key_mod", pathlib.Path("API_Key.py"))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
def sh_escape(v): return "'" + str(v).replace("'", "'\\''") + "'"
print(f"export REPO2SKILL_BASE_URL=${{REPO2SKILL_BASE_URL:-{sh_escape(m.base_url)}}}")
print(f"export REPO2SKILL_API_KEY=${{REPO2SKILL_API_KEY:-{sh_escape(m.api_key)}}}")
print(f"export REPO2SKILL_MODEL=${{REPO2SKILL_MODEL:-{sh_escape(m.model)}}}")
PYEOF
)"
    fi
fi
if [[ -z "${REPO2SKILL_BASE_URL:-}" || -z "${REPO2SKILL_API_KEY:-}" || -z "${REPO2SKILL_MODEL:-}" ]]; then
    echo "[ERROR] Missing API config. Set env vars or populate API_Key.py."
    exit 1
fi
export REPO2SKILL_BASE_URL REPO2SKILL_API_KEY REPO2SKILL_MODEL

MODEL_NAME="${REPO2SKILL_MODEL}"

# ── pick test tasks (one per source) ─────────────────────────────────────────
if [[ ${#TASK_IDS[@]} -eq 0 ]]; then
    readarray -t TASK_IDS < <(python3 - <<'PYEOF'
import pathlib, re
for source in ["code_repo", "code_doc", "domain_knowledge_doc"]:
    root = pathlib.Path(f"skill_evaluation/{source}")
    if not root.exists():
        continue
    for f in sorted(root.rglob("task.toml")):
        text = f.read_text(encoding="utf-8")
        status_m = re.search(r'status\s*=\s*"(\w+)"', text, re.MULTILINE)
        id_m = re.search(r'task_id\s*=\s*"([^"]+)"', text, re.MULTILINE)
        if status_m and id_m and status_m.group(1) == "enabled":
            print(id_m.group(1))
            break
PYEOF
)
    if [[ ${#TASK_IDS[@]} -eq 0 ]]; then
        echo "[ERROR] No enabled tasks found in skill_evaluation/."
        exit 1
    fi
fi

log() { echo "[$(date '+%H:%M:%S')] $*"; }

log "=========================================="
log "  Smoke test: ${#TASK_IDS[@]} task(s)"
for _tid in "${TASK_IDS[@]}"; do log "    - $_tid"; done
log "  Model:      $MODEL_NAME"
log "=========================================="

PIPELINE="python3 scripts/pipeline.py"
PASS_COUNT=0
FAIL_COUNT=0
FAIL_METHODS=()
FORMAT_ERRORS=0

GEN_METHODS=(naive_prompt SkillNet-main skillseekers skill-creator-v2)
ALL_METHODS=(noskill naive_prompt SkillNet-main skillseekers evoskill skill-creator-v2)

# ── Ensure claude CLI is on PATH ─────────────────────────────────────────────
if ! command -v claude &>/dev/null; then
    if [[ -n "${CLAUDE_CODE_EXECPATH:-}" && -x "$CLAUDE_CODE_EXECPATH" ]]; then
        mkdir -p "$HOME/.local/bin"
        ln -sf "$CLAUDE_CODE_EXECPATH" "$HOME/.local/bin/claude"
    fi
fi
export PATH="$HOME/.local/bin:$PATH"

# ── Clean stale proxy and start a shared one ─────────────────────────────────
if command -v lsof &>/dev/null; then
    STALE_PIDS=$(lsof -ti :4000 2>/dev/null || true)
    if [[ -n "$STALE_PIDS" ]]; then
        log "Killing stale proxy on :4000"
        kill -9 $STALE_PIDS 2>/dev/null || true
        sleep 1
    fi
fi

PROXY_LOG="/tmp/anthropic_proxy_test_$(date +%H%M%S).log"
PROXY_PID_FILE="/tmp/anthropic_proxy_test.pid"
export PROXY_USAGE_LOG="/tmp/anthropic_proxy_usage_test_$(date +%H%M%S).jsonl"
: > "$PROXY_USAGE_LOG"

python3 - "$PROXY_LOG" "$PROXY_PID_FILE" <<'PYEOF' &
import os, subprocess, sys, time
from pathlib import Path
repo = Path.cwd()
sys.path.insert(0, str(repo / "baseline" / "_shared"))
base = os.environ.get("REPO2SKILL_BASE_URL")
key = os.environ.get("REPO2SKILL_API_KEY")
model = os.environ.get("REPO2SKILL_MODEL")
env = {**os.environ, "BACKEND_URL": base, "BACKEND_KEY": key, "BACKEND_MODEL": model, "PROXY_PORT": "4000", "PROXY_USAGE_LOG": os.environ.get("PROXY_USAGE_LOG", "")}
log = open(sys.argv[1], "wb")
p = subprocess.Popen([sys.executable, str(repo / "baseline" / "_shared" / "anthropic_proxy.py")],
                     env=env, stdout=log, stderr=log)
Path(sys.argv[2]).write_text(str(p.pid))
p.wait()
PYEOF
PROXY_STARTER_PID=$!

for i in $(seq 1 20); do
    if no_proxy=127.0.0.1 curl -sf http://127.0.0.1:4000/health &>/dev/null; then
        log "[ok] shared anthropic proxy healthy on :4000"
        break
    fi
    sleep 1
done
if ! no_proxy=127.0.0.1 curl -sf http://127.0.0.1:4000/health &>/dev/null; then
    log "[WARN] shared proxy did not become healthy"
fi

cleanup_proxy() {
    kill "$(cat "$PROXY_PID_FILE" 2>/dev/null)" 2>/dev/null || true
    if command -v lsof &>/dev/null; then
        lsof -ti :4000 2>/dev/null | xargs -r kill -9 2>/dev/null || true
    fi
}
trap cleanup_proxy EXIT

# ── Phase 1: Skill generation (4 methods × N tasks, sequential) ──────────────
log ""
log "=== Phase 1: Skill generation ==="

for TASK_ID in "${TASK_IDS[@]}"; do
    log "  ── Task: $TASK_ID ──"
    for method in "${GEN_METHODS[@]}"; do
        log "  Generating: $method ($TASK_ID) ..."
        if $PIPELINE \
            --task-id "$TASK_ID" --source all --skill-method "$method" \
            --max-parallel 1 --trials 1 --overwrite \
            --skip-build-data-source --skip-convert --skip-eval \
            2>&1 | tail -5; then
            log "  [ok] $method generate done"
        else
            log "  [FAIL] $method generate failed"
            FAIL_COUNT=$((FAIL_COUNT + 1))
            FAIL_METHODS+=("${method}(gen:${TASK_ID})")
        fi
    done
done

# evoskill: try to find noskill trajectories, generate from them
EVOSKILL_TASKS=()
for TASK_ID in "${TASK_IDS[@]}"; do
    log "  Generating: evoskill ($TASK_ID) ..."
    TRAJ_JSON=$(find results/ -path "*noskill*${TASK_ID}*/trajectory.json" 2>/dev/null | head -1 || true)
    if [[ -z "$TRAJ_JSON" ]]; then
        TRAJ_JSON=$(find test_fixtures/evoskill_trajectories/ -name trajectory.json 2>/dev/null | head -1 || true)
    fi
    if [[ -n "$TRAJ_JSON" ]]; then
        TRAJ_TASK_ID=$(echo "$TRAJ_JSON" | grep -oP '[^/]+(?=/trial_)' || true)
        EVAL_TID="${TRAJ_TASK_ID:-$TASK_ID}"
        if $PIPELINE \
            --task-id "$EVAL_TID" --source all --skill-method evoskill \
            --max-parallel 1 --trials 1 --overwrite \
            --skip-build-data-source --skip-convert --skip-eval \
            --trajectory-json "$TRAJ_JSON" \
            2>&1 | tail -5; then
            EVOSKILL_TASKS+=("$EVAL_TID")
            log "  [ok] evoskill generate done (task: $EVAL_TID)"
        else
            log "  [FAIL] evoskill generate failed"
            FAIL_COUNT=$((FAIL_COUNT + 1))
            FAIL_METHODS+=("evoskill(gen:${TASK_ID})")
        fi
    else
        log "  [skip] evoskill ($TASK_ID): no trajectory available"
    fi
done

# ── Phase 2: SKILL.md format check ──────────────────────────────────────────
log ""
log "=== Phase 2: SKILL.md format check ==="

check_skill_format() {
    local method="$1"
    local skill_file="$2"
    local task_id="${3:-}"
    local label="$method"
    [[ -n "$task_id" ]] && label="$method ($task_id)"

    if [[ ! -f "$skill_file" ]]; then
        log "  [FAIL] $label: SKILL.md not found at $skill_file"
        FORMAT_ERRORS=$((FORMAT_ERRORS + 1))
        return 0
    fi

    local size
    size=$(stat --printf="%s" "$skill_file" 2>/dev/null || stat -f%z "$skill_file" 2>/dev/null || echo 0)
    if [[ "$size" -lt 50 ]]; then
        log "  [FAIL] $label: SKILL.md too small (${size} bytes)"
        FORMAT_ERRORS=$((FORMAT_ERRORS + 1))
        return 0
    fi

    local errors
    errors=$(python3 - "$skill_file" <<'PYEOF'
import sys, pathlib

path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
errors = []

if not text.startswith("---"):
    errors.append("missing opening '---' frontmatter")
else:
    parts = text.split("---", 2)
    if len(parts) < 3:
        errors.append("missing closing '---' frontmatter")
    else:
        fm = parts[1]
        if "name:" not in fm:
            errors.append("frontmatter missing 'name' field")
        if "description:" not in fm:
            errors.append("frontmatter missing 'description' field")
        for bad in ["title:", "summary:", "version:"]:
            if bad in fm:
                errors.append(f"frontmatter has forbidden field '{bad.rstrip(':')}'")

if errors:
    print("; ".join(errors))
PYEOF
)

    if [[ -n "$errors" ]]; then
        log "  [FAIL] $label: $errors"
        FORMAT_ERRORS=$((FORMAT_ERRORS + 1))
        return 0
    fi

    log "  [ok] $label: valid SKILL.md (${size} bytes)"
    return 0
}

for TASK_ID in "${TASK_IDS[@]}"; do
    for method in "${GEN_METHODS[@]}"; do
        SKILL_FILE=$(find "generated_skills/${method}/" -path "*${TASK_ID}*SKILL.md" 2>/dev/null | head -1 || true)
        if [[ -z "$SKILL_FILE" ]]; then
            SKILL_FILE=$(find "generated_skills/${method}/${MODEL_NAME}/" -path "*${TASK_ID}*SKILL.md" 2>/dev/null | head -1 || true)
        fi
        check_skill_format "$method" "${SKILL_FILE:-generated_skills/${method}/NOT_FOUND}" "$TASK_ID"
    done
done

for EVOSKILL_TID in "${EVOSKILL_TASKS[@]+"${EVOSKILL_TASKS[@]}"}"; do
    SKILL_FILE=$(find "generated_skills/evoskill/" -path "*${EVOSKILL_TID}*SKILL.md" 2>/dev/null | head -1 || true)
    check_skill_format "evoskill" "${SKILL_FILE:-generated_skills/evoskill/NOT_FOUND}" "$EVOSKILL_TID"
done

# ── Phase 3: Evaluation (all 6 methods × N tasks) ────────────────────────────
log ""
log "=== Phase 3: Evaluation ==="

TOTAL_EVAL=0
for TASK_ID in "${TASK_IDS[@]}"; do
    log "  ── Task: $TASK_ID ──"
    for method in "${ALL_METHODS[@]}"; do
        EXTRA_ARGS=()
        EVAL_TASK="$TASK_ID"
        if [[ "$method" == "evoskill" ]]; then
            # Check if evoskill was generated for this task
            EVOSKILL_MATCH=false
            for etid in "${EVOSKILL_TASKS[@]+"${EVOSKILL_TASKS[@]}"}"; do
                if [[ "$etid" == "$TASK_ID" ]]; then
                    EVOSKILL_MATCH=true
                    break
                fi
            done
            if [[ "$EVOSKILL_MATCH" != true ]]; then
                log "  [skip] evoskill eval ($TASK_ID): no skill generated"
                continue
            fi
            TRAJ_JSON=$(find results/ -path "*noskill*${TASK_ID}*/trajectory.json" 2>/dev/null | head -1 || true)
            if [[ -n "$TRAJ_JSON" ]]; then
                TRAJ_DIR=$(dirname "$(dirname "$TRAJ_JSON")")
                EXTRA_ARGS+=(--trajectory-dir "$(dirname "$TRAJ_DIR")")
            fi
        fi

        TOTAL_EVAL=$((TOTAL_EVAL + 1))
        log "  Evaluating: $method ($EVAL_TASK) ..."
        if $PIPELINE \
            --task-id "$EVAL_TASK" --source all --skill-method "$method" \
            --max-parallel 1 --trials 1 \
            --skip-build-data-source --skip-convert --skip-generate-skills \
            "${EXTRA_ARGS[@]+"${EXTRA_ARGS[@]}"}" \
            2>&1 | tail -5; then
            PASS_COUNT=$((PASS_COUNT + 1))
            log "  [ok] $method eval done"
        else
            FAIL_COUNT=$((FAIL_COUNT + 1))
            FAIL_METHODS+=("${method}(eval:${EVAL_TASK})")
            log "  [FAIL] $method eval failed"
        fi
    done
done

# ── Summary ─────────────────────────────────────────────────────────────────
log ""
log "=========================================="
log "  Smoke test results"
log "=========================================="
log "  Tasks:          ${TASK_IDS[*]}"
log "  Eval passed:    $PASS_COUNT / $TOTAL_EVAL"
log "  Format errors:  $FORMAT_ERRORS"

if [[ $FAIL_COUNT -gt 0 ]]; then
    log "  Failed:         ${FAIL_METHODS[*]}"
fi

if [[ $FAIL_COUNT -eq 0 && $FORMAT_ERRORS -eq 0 ]]; then
    log ""
    log "  All checks passed! Safe to run:"
    log "    bash run_all_baselines.sh --max-parallel 20"
    exit 0
else
    log ""
    log "  Some checks failed. Fix issues before running full benchmark."
    exit 1
fi
