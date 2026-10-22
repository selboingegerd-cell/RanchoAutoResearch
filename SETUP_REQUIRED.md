# Setup required

Before the first run, set one provider credential in the PowerShell session:

```powershell
$env:OPENAI_API_KEY = "<YOUR_OPENAI_API_KEY>"
```

`config.arc.yaml` is a local, Git-ignored file; on a fresh clone, create it by copying `config.researchclaw.example.yaml` (see `START_HERE.md`). It currently uses the OpenAI-compatible backend and reads `OPENAI_API_KEY`. No provider keys were found in the current system environment, and no secret has been written to Git-tracked files.

Optional alternatives supported by the current CLI are OpenRouter, DeepSeek, MiniMax, Ollama, or ACP. Change `llm` in `config.arc.yaml` before using one of those backends. ACP also requires a working `acpx` command and an ACP-compatible CLI; that path is not ready in the current non-interactive Windows shell.

Docker Desktop is installed and was started successfully. The active configuration uses the local `sandbox` executor, so no Docker image build is required for the first run. If switching `experiment.mode` to `docker`, first build the official image documented in `config.arc.yaml`.

The USD 5 cost guardrail comes from `hitl.cost_budget_usd` in `config.arc.yaml`. Passing `--mode co-pilot` is optional: the built-in presets define no budget, so the CLI keeps the configured `hitl.cost_budget_usd`.

