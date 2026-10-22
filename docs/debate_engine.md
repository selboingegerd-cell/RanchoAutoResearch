# 独立评审、辩论与候选择优

本文对应选择性同步的上游 `main`：`be4ba4755bf1b52220f25e13b2293b5956590070`。

## 已接入的阶段

- **Stage 8 假设生成**：可选多模型辩论（`debate.py`）或 Best-of-N 候选择优（`tournament.py`）。两者都启用且候选数至少为 2 时，候选择优优先。
- **Stage 18 同行评审、Stage 20 质量门控**：设置 `reviewer_model` 后由独立客户端评审；未设置时复用作者客户端。
- Stage 9、Stage 14 尚未接入上述辩论/择优引擎。引擎可供其他阶段调用，但配置开关目前只改变 Stage 8。

新开关默认关闭，现有配置继续使用原有流程。

## 配置

在现有配置的 `llm` 段添加所需选项；模型名称须被当前服务端支持：

```yaml
llm:
  primary_model: "your-primary-model"
  reviewer_model: "your-reviewer-model"
  fallback_models:
    - "your-third-model"
  debate_enabled: true
  debate_rounds: 1
  tournament_enabled: false
  tournament_candidates: 3
```

`reviewer_model` 留空时复用作者客户端。只设置模型名称时，评审客户端使用主客户端的服务地址和密钥；若评审使用另一个服务端，应同时明确设置 `reviewer_provider`、`reviewer_base_url`、`reviewer_api_key_env`（或 `reviewer_api_key`）。评审客户端没有回退模型链。

辩论 panel 按 `primary_model + reviewer_model + fallback_models` 去重，成员共用主客户端的服务地址和密钥。因此这些模型名必须在主服务端上可调用；`reviewer_base_url` 只影响评委客户端。只有一个模型时仍可运行，但只是同一模型扮演多个角色。

## 多模型辩论

1. 从当前领域的提示词库读取角色，将角色依次分配给 panel 成员。
2. 每个角色先给出初始观点；响应为空或调用失败时重试一次，仍失败则舍弃该角色。
3. 每轮反驳读取上一轮所有观点的快照。反驳失败时保留该角色之前的有效观点。
4. 有独立评委客户端时，由评委评分、排名，主客户端根据评分和观点合成假设；否则同一客户端完成评估与合成。

开场和反驳的默认预算为 8192 tokens。三角色、一轮反驳、评分与合成分开的正常路径共调用 8 次，不含失败重试。

记录位于 Stage 8 的 `perspectives/`：

- `{role}.r0.md`、`{role}.r{round}.md`：各轮观点。
- `debate_scores.md`：评分与合成分开时的评估结果。
- `debate_record.json`：模型、角色、轮数、存活视角及评委/合成器信息。

`ARC_DEBATE_ROUNDS` 可覆盖反驳轮数，最低为 0；`ARC_ABL_DISABLE_DEBATE=1` 将角色收缩为一个。全部角色失败时，Stage 8 回退到默认假设。

## Best-of-N 候选择优

设置 `tournament_enabled: true` 且 `tournament_candidates >= 2` 后，Stage 8 生成多个候选假设集并由评委选择一个；最终仍只写一份 `hypotheses.md`。生成客户端为可用的辩论 panel，或原有主客户端。

空响应和失败候选不参与评分。只有一个有效候选时直接采用它；评委响应无法使用时采用第一个有效候选；全部候选失败则报错。

记录位于 Stage 8 的 `tournament/`：`hypset_N.md`、`judge_verdict.md`、`tournament_record.json`。环境变量 `ARC_TOURNAMENT_CANDIDATES` 可覆盖候选数，`ARC_ABL_DISABLE_TOURNAMENT=1` 将候选收缩为一个。

## 本地 ACP/Relay 兼容

ACP/Relay 始终复用本地客户端，不因 `reviewer_model` 或 `debate_enabled` 建立新的 HTTP 客户端。辩论开关在这两种后端上保留原来的单客户端多视角流程；显式开启候选择优时，通过同一本地客户端生成和评判候选。无法获取模型身份时记录为 `unknown`，不会将同一客户端标记为独立评委。

ACP 保留本地 `--deny-all` 权限策略和 JSON-RPC 最终答案提取，并支持配置轮数：

```yaml
llm:
  provider: "acp"
  acp:
    agent: "codex"
    max_turns: 1
```

HTTP、ACP 和 Relay 的 `chat()` 默认清理推理标记；需要保留时可显式传 `strip_thinking=False`。没有推理标记的文本保持原样。

Stage 18 另写 `review_provenance.json` 并在 `reviews.md` 开头记录作者和评委模型。独立性标记仅比较模型名称，不是对服务端或实际身份的验证。
