#!/usr/bin/env bash
# Stages 1-8 with the file-relay LLM backend (see researchclaw/llm/relay_client.py).
set -euo pipefail

task_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
experiment_root="${RESEARCHCLAW_WORKSPACE_DIR:-$task_root/../local-experiments}"
cd "$experiment_root"
experiment_root="$PWD"
export RESEARCHCLAW_RELAY_DIR="${RESEARCHCLAW_RELAY_DIR:-$experiment_root/.researchclaw/relay}"
export PYTHONUNBUFFERED=1

exec "$task_root/.venv/bin/researchclaw" run "$@" \
  --config "$experiment_root/config_relay_ideas.yaml" \
  --to-stage HYPOTHESIS_GEN \
  --no-graceful-degradation
