#!/usr/bin/env bash
# _common.sh — Shared setup for run_all_generate.sh and run_all_eval.sh
# Source this file; do not execute directly.

_REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$_REPO_ROOT"

# ── Defaults ─────────────────────────────────────────────────────────────────
MAX_PARALLEL=20
TRIALS=3
MODEL_NAME="${REPO2SKILL_MODEL:-}"
RUN_ID="${REPO2SKILL_RUN_ID:-}"
RUN_ID_EXPLICIT=false
SKIP_NOSKILL=false
DRY_RUN=false
ONLY_METHODS=()
EXTERNAL_TASK_IDS_FILE=""

PIPELINE="python3 scripts/pipeline.py"

# ── Helpers ──────────────────────────────────────────────────────────────────
log() { echo "[$(date '+%H:%M:%S')] $*"; }

run() {
    log "RUN: $*"
    if [[ "$DRY_RUN" == true ]]; then return 0; fi
    "$@"
}

should_run() {
    local method="$1"
    if [[ ${#ONLY_METHODS[@]} -eq 0 ]]; then return 0; fi
    for m in "${ONLY_METHODS[@]}"; do
        [[ "$m" == "$method" ]] && return 0
    done
    return 1
}

# ── Parse common args (unknown args are silently skipped) ────────────────────
parse_common_args() {
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --max-parallel)  MAX_PARALLEL="$2";              shift 2 ;;
            --model-name)    MODEL_NAME="$2";                shift 2 ;;
            --run-id)        RUN_ID="$2"; RUN_ID_EXPLICIT=true; shift 2 ;;
            --trials)        TRIALS="$2";                    shift 2 ;;
            --only)          ONLY_METHODS+=("$2");           shift 2 ;;
            --task-ids-file) EXTERNAL_TASK_IDS_FILE="$2";    shift 2 ;;
            --skip-noskill)  SKIP_NOSKILL=true;              shift ;;
            --dry-run)       DRY_RUN=true;                   shift ;;
            --help|-h)       head -20 "${BASH_SOURCE[1]:-$0}"; exit 0 ;;
            *)               shift ;;
        esac
    done
}

# ── Validate API config ─────────────────────────────────────────────────────
common_validate_api() {
    if [[ -z "${REPO2SKILL_BASE_URL:-}" || -z "${REPO2SKILL_API_KEY:-}" || -z "${REPO2SKILL_MODEL:-}" ]]; then
        if [[ -f "$_REPO_ROOT/API_Key.py" ]]; then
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
    MODEL_NAME="${MODEL_NAME:-${REPO2SKILL_MODEL}}"
    export REPO2SKILL_BASE_URL REPO2SKILL_API_KEY REPO2SKILL_MODEL
}

# ── Claude CLI ───────────────────────────────────────────────────────────────
common_setup_claude_cli() {
    if ! command -v claude &>/dev/null; then
        if [[ -n "${CLAUDE_CODE_EXECPATH:-}" && -x "$CLAUDE_CODE_EXECPATH" ]]; then
            mkdir -p "$HOME/.local/bin"
            ln -sf "$CLAUDE_CODE_EXECPATH" "$HOME/.local/bin/claude"
        fi
    fi
    export PATH="$HOME/.local/bin:$PATH"
}

# ── Anthropic proxy (idempotent — skips if already running) ──────────────────
common_start_proxy() {
    if [[ "$DRY_RUN" == true ]]; then return 0; fi
    local port="${REPO2SKILL_PROXY_PORT:-4000}"
    export REPO2SKILL_PROXY_PORT="$port"
    local pid_file="/tmp/anthropic_proxy_${port}.pid"
    if no_proxy=127.0.0.1 curl -sf "http://127.0.0.1:${port}/health" &>/dev/null; then
        log "[ok] anthropic proxy already running on :${port}"
        return 0
    fi
    if command -v lsof &>/dev/null; then
        local stale
        stale=$(lsof -ti :"$port" 2>/dev/null || true)
        if [[ -n "$stale" ]]; then
            log "Killing stale proxy on :${port}"
            kill -9 $stale 2>/dev/null || true
            sleep 1
        fi
    fi
    export PROXY_USAGE_LOG="${PROXY_USAGE_LOG:-/tmp/anthropic_proxy_usage_$(date +%H%M%S).jsonl}"
    : > "$PROXY_USAGE_LOG"
    local proxy_log="/tmp/anthropic_proxy_$(date +%H%M%S).log"
    python3 - "$proxy_log" "$pid_file" "$port" <<'PYEOF' &
import os, subprocess, sys
from pathlib import Path
repo = Path.cwd()
sys.path.insert(0, str(repo / "baseline" / "_shared"))
env = {**os.environ,
       "BACKEND_URL": os.environ.get("REPO2SKILL_BASE_URL"),
       "BACKEND_KEY": os.environ.get("REPO2SKILL_API_KEY"),
       "BACKEND_MODEL": os.environ.get("REPO2SKILL_MODEL"),
       "PROXY_PORT": sys.argv[3],
       "PROXY_USAGE_LOG": os.environ.get("PROXY_USAGE_LOG", "")}
log = open(sys.argv[1], "wb")
p = subprocess.Popen([sys.executable, str(repo / "baseline" / "_shared" / "anthropic_proxy.py")],
                     env=env, stdout=log, stderr=log)
Path(sys.argv[2]).write_text(str(p.pid))
p.wait()
PYEOF
    for _ in $(seq 1 20); do
        if no_proxy=127.0.0.1 curl -sf "http://127.0.0.1:${port}/health" &>/dev/null; then
            log "[ok] anthropic proxy started on :${port}"
            break
        fi
        sleep 1
    done
    if ! no_proxy=127.0.0.1 curl -sf "http://127.0.0.1:${port}/health" &>/dev/null; then
        log "[WARN] proxy did not become healthy"
    fi
    trap 'kill $(cat "'"$pid_file"'" 2>/dev/null) 2>/dev/null || true; if command -v lsof &>/dev/null; then lsof -ti :'"$port"' 2>/dev/null | xargs -r kill -9 2>/dev/null || true; fi' EXIT
}

# ── Disable benchmark_v1 tasks ──────────────────────────────────────────────
common_disable_bv1() {
    python3 - <<'PYEOF'
import pathlib, re
bv1 = pathlib.Path("skill_evaluation/domain_knowledge_doc/benchmark_v1")
if bv1.exists():
    count = 0
    for f in bv1.rglob("task.toml"):
        text = f.read_text(encoding="utf-8")
        new = re.sub(r'^(status\s*=\s*)"enabled"', r'\1"disabled"', text, flags=re.MULTILINE)
        if new != text:
            f.write_text(new, encoding="utf-8")
            count += 1
    if count:
        print(f"[ok] Disabled {count} benchmark_v1 tasks")
PYEOF
}

# ── Generate task ID list ────────────────────────────────────────────────────
common_generate_task_ids() {
    TASK_IDS_FILE="$(mktemp /tmp/code_repo_task_ids_XXXX.txt)"
    if [[ -n "$EXTERNAL_TASK_IDS_FILE" ]]; then
        if [[ ! -f "$EXTERNAL_TASK_IDS_FILE" ]]; then
            echo "[ERROR] --task-ids-file not found: $EXTERNAL_TASK_IDS_FILE"
            exit 1
        fi
        cp "$EXTERNAL_TASK_IDS_FILE" "$TASK_IDS_FILE"
        log "[ok] Using external task-ids file: $EXTERNAL_TASK_IDS_FILE"
    else
        python3 - "$TASK_IDS_FILE" <<'PYEOF'
import pathlib, re, sys
roots = [pathlib.Path("skill_evaluation") / s for s in ("code_repo", "code_doc", "domain_knowledge_doc")]
ids = []
for root in roots:
    if not root.exists():
        continue
    for f in sorted(root.rglob("task.toml")):
        text = f.read_text(encoding="utf-8")
        sm = re.search(r'^status\s*=\s*"(\w+)"', text, re.MULTILINE)
        im = re.search(r'^task_id\s*=\s*"([^"]+)"', text, re.MULTILINE)
        if sm and im and sm.group(1) == "enabled":
            ids.append(im.group(1))
pathlib.Path(sys.argv[1]).write_text("\n".join(ids) + "\n", encoding="utf-8")
print(f"[ok] {len(ids)} enabled tasks → {sys.argv[1]}")
PYEOF
    fi
    TASK_COUNT=$(wc -l < "$TASK_IDS_FILE")
    log "Task list: $TASK_IDS_FILE ($TASK_COUNT tasks)"
    export TASK_IDS_FILE
}

# ── Full init ────────────────────────────────────────────────────────────────
common_init() {
    if [[ "$RUN_ID_EXPLICIT" == true ]]; then
        export REPO2SKILL_RUN_ID="$RUN_ID"
        export REPO2SKILL_RUN_ID_AUTO=0
    elif [[ -n "${REPO2SKILL_RUN_ID:-}" ]]; then
        RUN_ID="$REPO2SKILL_RUN_ID"
        export REPO2SKILL_RUN_ID_AUTO=0
    else
        RUN_ID="$(date +%Y%m%d-%H%M%S)"
        export REPO2SKILL_RUN_ID="$RUN_ID"
        export REPO2SKILL_RUN_ID_AUTO=1
    fi
    common_validate_api
    common_setup_claude_cli
    common_start_proxy
    common_disable_bv1
    common_generate_task_ids
    if should_run "skillseekers"; then
        if ! command -v skill-seekers &>/dev/null && ! python3 -m skill_seekers --help &>/dev/null 2>&1; then
            log "Installing skill-seekers..."
            run pip install skill-seekers
        fi
        export PATH="$HOME/.local/bin:$PATH"
    fi
    local run_id_note="$REPO2SKILL_RUN_ID"
    if [[ "${REPO2SKILL_RUN_ID_AUTO:-0}" == "1" ]]; then
        run_id_note="$run_id_note (auto)"
    fi
    log "Config: max-parallel=$MAX_PARALLEL  trials=$TRIALS  model=$MODEL_NAME  run_id=$run_id_note"
}
