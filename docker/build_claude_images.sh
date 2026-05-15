#!/usr/bin/env bash
# Build Claude Code CLI / CCR Docker images for GitTaskBench evaluation.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "=== Building gittaskbench-claude-light:v1 ==="
docker build \
    -t gittaskbench-claude-light:v1 \
    -f "$SCRIPT_DIR/Dockerfile.claude" \
    "$SCRIPT_DIR"

echo ""
echo "=== Building gittaskbench-claude-heavy:v1 ==="
docker build \
    -t gittaskbench-claude-heavy:v1 \
    -f "$SCRIPT_DIR/Dockerfile.claude-heavy" \
    "$SCRIPT_DIR"

echo ""
echo "Done. Images built:"
docker images --format "  {{.Repository}}:{{.Tag}}  {{.Size}}" | grep gittaskbench-claude
