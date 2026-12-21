# wave5b_humanaxis · v2 复跑说明

## 本次做了什么

1. 在 14.4GB 空闲资源下重新启动 **S1（旧核 + Madoka ON）**，外置核 24096（19 agents 含 eureka，old-config `deepseek-flash`），
   SI dev 栈 25173/29333/43333/28770 全就绪。
2. 通过 CDP 在真实 Cherry UI 上安装 MutationObserver（`performance.now()`），
   用 native setter + `input` + `Enter` 注入 `只回复 OK`，连续 3 轮 warmup。
3. 结果：注入已被派发，但 **60s 内无 assistant 可见文本、无停止按钮、observer 仅 1–4 次 mutation**，3/3 无回合。
   因此 H1/H2/H3/H4 无任何样本；S0/S2 未进入。

## 目录

| 路径 | 内容 |
|---|---|
| `SUMMARY.md` | 结论、事实、端点表（全不可判定）、D-T 类器械发现、剩余项 |
| `per_stack/status.json` | 六问回答与三栈状态 |
| `per_stack/s1_*.json` | 每次采样的结构化记录（warmup/preflight/observer/redfirst 字段） |
| `samples/*.jsonl` | 样本行（本轮为空或仅失败记录） |
| `launch/launch_stack_v2.py` | S1/S2 启动器（`--keep` 常驻父、`--no-wait`；S2 私有 24097/truth DB） |
| `rig/probe_ui.py` | H1/H2/H3/H4 采样器（真实鼠标 STOP、code wall、progress heartbeat） |
| `rig/orchestrate.py` | 单次 shell 调用内 boot→F40 采样→清理 的编排（应对 shell 边界清树） |
| `rig/summarize.py` | 聚合 p50/p95、H3 逐轮、差值（有样本时） |
| `cleanup.json` | 清理结果（端口全 FREE） |
| `f40_runs/**` | F40 适配器证据（本轮的 `result.json` / `time_wall.json` / `stdout.log` 等） |

## 关键工艺事实（供给下一次复跑）

- **不要**在多条 shell 调用之间保持 detached dev 栈：新 shell 调用会清掉上一调用的树。
  正确形态 = `rig/orchestrate.py` 单次调用内 boot（keeper）→ 逐 case 调 F40 → 统一清理。
- **不要**把 launcher 放在 adapter 的 PID 树里等就绪：electron-vite 构建树 RSS >1GB 会被资源门拦。
- **不要**让 launcher 先退出再采样：PID 复用会让后续 adapter 把 dev 当自己的子进程清掉；用 `--keep`。
- **下一步定位点**：真实 UI 发送后无回合，优先核对 UI 会话↔核会话绑定；
  已见 `Agent session history unavailable … fetch-error`，且 bridge 侧确有 `ses_.../session/status` 200。
  建议先在 UI 明确点选 agent 卡片并确认 `activeSessionId` 发生变化，再开始采样。
