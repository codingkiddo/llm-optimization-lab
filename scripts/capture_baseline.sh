#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ -n "$(git status --porcelain)" ]]; then
    echo "FAIL: Git working tree is not clean"
    exit 1
fi

RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$$"
RUN_DIR="$ROOT/artifacts/baseline/$RUN_ID"

mkdir -p "$RUN_DIR"

echo "Capturing baseline environment..."
echo "Run ID: $RUN_ID"

# 1. Environment qualification
python3 scripts/verify_environment.py \
    > "$RUN_DIR/environment.txt" 2>&1

# 2. Git provenance
{
    echo "run_id=$RUN_ID"
    echo "captured_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "git_branch=$(git branch --show-current)"
    echo "git_commit=$(git rev-parse HEAD)"
    echo "git_clean=YES"
} > "$RUN_DIR/provenance.txt"

# 3. System information
{
    uname -a
    sw_vers
    echo "Memory bytes: $(sysctl -n hw.memsize)"
    echo "Logical CPUs: $(sysctl -n hw.logicalcpu)"
} > "$RUN_DIR/system.txt"

# 4. Ollama server version
curl -fsS --max-time 10 \
    http://127.0.0.1:11434/api/version \
    > "$RUN_DIR/ollama-version.json"

# 5. Model inventory with digests
curl -fsS --max-time 10 \
    http://127.0.0.1:11434/api/tags \
    > "$RUN_DIR/models.json"

# 6. Runtime configuration fingerprint
shasum -a 256 config/lab.env \
    > "$RUN_DIR/config-sha256.txt"

# 7. Currently loaded models
ollama ps > "$RUN_DIR/loaded-models.txt" 2>&1

# 8. Evidence integrity
(
    cd "$RUN_DIR"

    shasum -a 256 \
        environment.txt \
        provenance.txt \
        system.txt \
        ollama-version.json \
        models.json \
        config-sha256.txt \
        loaded-models.txt \
        > SHA256SUMS

    shasum -a 256 -c SHA256SUMS
)

echo ""
echo "BASELINE CAPTURE: PASS"
echo "Evidence directory: $RUN_DIR"
