#!/bin/bash
set -e

mkdir -p /logs/verifier
PYTHON_BIN="${PYTHON:-python3}"
RESULT_JSONL="/logs/verifier/benchmark_result.jsonl"

OUTPUT_PATH="/workspace/output/deoldify_artistic.webp"
GROUNDTRUTH_PATH="/workspace/data/groundtruth/DeOldify_02/gt.png"

set +e
if [ -n "$GROUNDTRUTH_PATH" ]; then
  "$PYTHON_BIN" /workspace/tests/test_script.py --output "$OUTPUT_PATH" --groundtruth "$GROUNDTRUTH_PATH" --result "$RESULT_JSONL" --ciede-thresh 2.0 --niqe-thresh 7.0
else
  "$PYTHON_BIN" /workspace/tests/test_script.py --output "$OUTPUT_PATH" --result "$RESULT_JSONL" --ciede-thresh 2.0 --niqe-thresh 7.0
fi
SCRIPT_EXIT=$?
set -e

# Derive pass/fail from the last JSONL entry.
PASS=$("$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
path = Path("/logs/verifier/benchmark_result.jsonl")
if not path.exists():
    print("0")
else:
    try:
        lines = path.read_text(encoding="utf-8").strip().splitlines()
        if not lines:
            print("0")
        else:
            last = json.loads(lines[-1])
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
