# 修复记录

## FIX-1（主根因）dev-51 agents.db 单行时间戳契约违反

| 项 | 内容 |
|---|---|
| 对象 | `D:\eureka_agent\test_reports\instances\dev-51\userData\Data\agents.db` |
| 变更 | `agents.updated_at`: `2026-11-12 08:56:35` → `2026-11-12T08:56:35.000Z`（1 行 1 字段） |
| 备份 | `fix/agents.db.bak_20261112_172202`（sqlite backup API 一致性快照） |
| 脚本 | `fix/apply_fix.py` |
| 写入者 | `test_reports/f34/r11/harness/_fix_model.py`（`updated_at=datetime('now')`，16:56:31 执行） |
| 未做 | 未改该 R11 脚本（F34 写面，按指令不碰） |

## FIX-2（发消息链路阻断）共享核默认模型漂移

| 项 | 内容 |
|---|---|
| 对象 | `C:\Users\jopsa\.config\opencode\opencode.json`（`EUREKA_KERNEL_CONFIG_PATH`，共享核配置） |
| 变更 | 顶层 `model`: `Cherry-deepseek/deepseek-flash` → `Cherry-deepseek/deepseek-v4-flash` |
| 依据 | 该 provider 的 models 仅有 `deepseek-v4-flash` / `deepseek-v4-pro`；`deepseek-flash` 不存在 |
| 备份 | `fix/opencode.config.bak_20261112_173430.json` |
| 脚本 | `fix/fix_kernel_default_model.py` |
| 生效方式 | `POST http://127.0.0.1:4096/config/reload`（核侧 InstanceState 失效，**不重启、不中断在飞会话**） |
| 复核 | `/config` → `model=Cherry-deepseek/deepseek-v4-flash`；`/provider` 模型表不变 |
| 影响面 | 共享核配置（全支线共用）。修复的是**原本不可解析的默认模型引用**，对既有会话无改写；新会话默认模型变为有效值 |

### 变更前失败证据（核日志）

```
timestamp=2026-11-12T09:30:08.665Z level=ERROR message="prompt_async failed"
sessionID=ses_e31069a8fffePcWJCmcnlaDHWk
cause="Cause([Die(ProviderModelNotFoundError: Model not found: Cherry-deepseek/deepseek-flash.
Did you mean: deepseek-v4-flash?)])"
```

### 配置内容核对（脱敏）

- `provider.Cherry-deepseek.npm = @ai-sdk/openai-compatible`，`baseURL = https://api.deepseek.com/v1`
- `models = {deepseek-v4-flash, deepseek-v4-pro}`
- `agent.eureka.mode = all`（eureka agent 在册）
- `subagent_depth = 1000000`

## 未触碰

- 人类 Cherry（pid 32184 / 23333）
- 共享核进程（pid 29028）与桥进程（pid 17960）——**未重启**
- `public/**`
- F34 代码与 R11 harness 脚本
- dev-51 进程（仅 renderer reload，进程未重启）
