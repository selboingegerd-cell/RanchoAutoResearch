# 当前状态

AutoResearchClaw 0.5.0 已安装到 `.venv`，配置验证、CLI、Python 导入和本地 sandbox 检查均已通过。尚未运行任何科研任务或调用付费 API。

# 启动环境

在仓库根目录执行：

```powershell
.\.venv\Scripts\Activate.ps1
$env:OPENAI_API_KEY = "<YOUR_OPENAI_API_KEY>"
researchclaw doctor --config config.arc.yaml
```

`config.arc.yaml` 是被 Git 忽略的本机配置，不随仓库提交。新克隆后先从模板复制一份：

```powershell
Copy-Item config.researchclaw.example.yaml config.arc.yaml
```

然后在 `config.arc.yaml` 末尾加入 HITL 段，启用 `co-pilot` 和 USD 5 成本上限：

```yaml
hitl:
  enabled: true
  mode: co-pilot
  cost_budget_usd: 5
```

# DeepSeek 科研策略层

把 `.env.example` 中的三项复制到已被 Git 忽略的 `.env`，只填写本机值：

```dotenv
DEEPSEEK_API_KEY=<YOUR_DEEPSEEK_API_KEY>
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-pro
```

也可以在启动 `researchclaw` 的同一个 PowerShell 进程里设置同名环境变量；
进程环境变量优先于 `.env`。配置后，Stage 13 默认执行
`DeepSeek thinks -> Codex implements/runs -> real metric -> DeepSeek analyzes`。
未配置或 API 失败时会明确记录 `DEEPSEEK_AVAILABLE=false` 并回退到原
Codex-only 循环。

填好 key 后先做一次真实 API smoke test（不会启动正式实验）：

```powershell
.\.venv\Scripts\python.exe -m researchclaw.experiment.deepseek_agent smoke
```

# 第一次运行

```powershell
researchclaw run --config config.arc.yaml --topic "<MY_RESEARCH_TOPIC>"
```

`config.arc.yaml` 已启用原生 `co-pilot` HITL，无需再传 `--mode co-pilot`。即使传了，USD 5 guardrail 也会保留：内置预设都不设预算，CLI 会沿用配置文件中的 `hitl.cost_budget_usd`。

# 需要我完成的事情

- 设置 `OPENAI_API_KEY`，或在 `config.arc.yaml` 中改选其他官方支持的 backend。
- 在 `.env` 中设置 `DEEPSEEK_API_KEY`，启用低 Codex 消耗的实验策略循环。
- 确认研究主题后再运行；不要添加 `--auto-approve`。

# 已发现的问题

- API Key 尚未配置，因此 `researchclaw doctor` 的 provider 检查会失败；设置 key 后再运行 doctor 即可验证 backend。
- Docker Engine 可用，但官方实验镜像尚未构建；当前使用无需镜像的本地 sandbox。
- Codex CLI 在当前非交互 shell 中被 Windows 拒绝启动，且未安装 `acpx`，所以未启用 ACP backend。
- OpenCode 未安装，相关可选功能已禁用。

# 上游同步基线

- Repository: `https://github.com/aiming-lab/AutoResearchClaw.git`
- Branch: `main`
- 原始基线: `e2e23c93b4943fd21cc531deb09850d8fda55357`
- 2026-10-22 选择性同步至: `be4ba4755bf1b52220f25e13b2293b5956590070`
- 已合入独立评审、Stage 8 辩论/候选择优、文献检索解析和可靠性修复；未合入服务商预设与领域基准数据更新。
- 保留 DeepSeek、Research State、本地 ACP/Relay、文献分批筛选与 40 张知识卡片；已删除的科研产物保持删除。
- 新功能配置与本地后端行为见 [debate_engine.md](docs/debate_engine.md)。
