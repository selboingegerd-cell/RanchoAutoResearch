#!/usr/bin/env bash
set -euo pipefail

task_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
experiment_root="${RESEARCHCLAW_WORKSPACE_DIR:-$task_root/../local-experiments}"
cd "$experiment_root"
experiment_root="$PWD"
export PATH="$HOME/.local/bin:$PATH"
export INITIAL_AGENT_MODE=read-only

# Final arguments keep every invocation within scoping, literature, and ideas.
exec "$task_root/.venv/bin/researchclaw" run "$@" \
  --config "$experiment_root/config_ideas.yaml" \
  --to-stage HYPOTHESIS_GEN \
  --no-graceful-degradation
