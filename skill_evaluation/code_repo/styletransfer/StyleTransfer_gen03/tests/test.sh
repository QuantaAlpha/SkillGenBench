#!/bin/bash
set -e

mkdir -p /logs/verifier
PYTHON_BIN="${PYTHON:-python3}"
RESULT_JSONL="/logs/verifier/benchmark_result.jsonl"
OUTPUT_PATH="/workspace/output/data/output-images/content_stylized_style_init-content.png"
GROUNDTRUTH_PATH="/workspace/data/groundtruth/StyleTransfer_gen03/content_stylized_style_init-content.png"
GROUNDTRUTH_DIR=""
PASS_INPUT_DIR="0"

SCRIPT_ARGS=(--output "$OUTPUT_PATH" --result "$RESULT_JSONL")
if [ -n "$GROUNDTRUTH_PATH" ]; then
  SCRIPT_ARGS+=(--groundtruth "$GROUNDTRUTH_PATH")
fi
if [ -n "$GROUNDTRUTH_DIR" ]; then
  SCRIPT_ARGS+=(--groundtruth-dir "$GROUNDTRUTH_DIR")
fi
if [ "$PASS_INPUT_DIR" = "1" ]; then
  SCRIPT_ARGS+=(--input-dir "/workspace/input")
fi

set +e
"$PYTHON_BIN" /workspace/tests/test_outputs.py "${SCRIPT_ARGS[@]}" 2>/dev/null
SCRIPT_EXIT=$?
set -e

if [ ! -f "$RESULT_JSONL" ]; then
  set +e
  STDOUT=$("$PYTHON_BIN" /workspace/tests/test_outputs.py "${SCRIPT_ARGS[@]}" 2>/dev/null)
  SCRIPT_EXIT=$?
  set -e
  if [ -n "$STDOUT" ]; then
    echo "$STDOUT" > "$RESULT_JSONL"
  fi
fi

PASS=$("$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
path = Path("/logs/verifier/benchmark_result.jsonl")
if not path.exists():
    print("0")
else:
    try:
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            print("0")
        else:
            try:
                last = json.loads(text.splitlines()[-1])
            except json.JSONDecodeError:
                last = json.loads(text)
            passed = bool(last.get("Result")) and bool(last.get("Process", True))
            print("1" if passed else "0")
    except Exception:
        print("0")
PY
)

if [ "$PASS" = "1" ]; then
  cat > /logs/verifier/ctrf.json <<'JSON'
{"results": {"summary": {"tests": 1, "passed": 1, "failed": 0}}}
JSON
  echo 1 > /logs/verifier/reward.txt
else
  cat > /logs/verifier/ctrf.json <<'JSON'
{"results": {"summary": {"tests": 1, "passed": 0, "failed": 1}}}
JSON
  echo 0 > /logs/verifier/reward.txt
fi

exit 0
