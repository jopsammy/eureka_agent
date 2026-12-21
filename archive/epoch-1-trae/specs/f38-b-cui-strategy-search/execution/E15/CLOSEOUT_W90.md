# f38-b · cui-panguan 收口（W87–W90）

> 本文件是**收口记录**，不替代 `FINAL_REPORT_W86.html`（覆盖 W81–W86）。本文件补 W87–W90。
> claim 上限 `model-conditional`；**不宣称产品可用 / 九成 / causal / 已闭合**。

## 1 本轮做了什么

| 波 | 事项 | 结果 |
|---|---|---|
| **W87** | 回合起点固定点（手记硬界） | **PASS**：改用 `message.user`（prompt 受理、pre-action；原核不发 `session.idle`）；真实 3 回合 = 3 起点，`user_seqs [1,6,11]`，每起点严格早于该回合 terminal；与 S0 **1:1**，固定点集合 ⊇ S0；红先证 10 对 |
| **W88b** | GUI/TUI 链路（真实 electron） | **部分**：boot 56.04s；治理面可见 PASS、回合起点 PASS、无崩溃 PASS、TUI 正确；检查点面板/回滚当时 UNDECIDABLE；**写工具回合 `model_network_error`（2/2）** |
| **W89** | 三阻塞归因 + 修复 | **均为环境，非产品红**：① 系统代理 `127.0.0.1:7890` 配了未启，Python 跟随 → 连接失败；② `madoka_inactive` 同源（主进程经同一死代理 → 桥未切 eureka）；③ 面板只是 W88b 无 UI 内消息。修：私有栈注入 `NO_PROXY=*` + 每实例 madoka 状态隔离。重跑：写成功 PASS、检查点+面板 PASS、无崩溃 PASS、回合起点 PASS；**回滚 PARTIAL（`no_safe_checkpoint`）** |
| **W90** | 回滚语义 | **不是覆盖 bug，是语义误读**：`covered` = "该点之后可回滚的写"，seq1 覆盖 probe2 **正确**；真正拦截是两个检查点 `coverage=partial`，`_safe` 要求 `complete` 或 `partial ∧ allow_partial ∧ human`。**核心层带 `allow_partial∧human` 实测 `applied`**（target=seq1、删 probe2、probe.txt 哈希不变、undo marker seq3）。**卡点在 UI 未下发 `allow_partial`**（`MessageMenubar.tsx:560` / `useMessageOperations.ts:856`） |

## 2 最终验收表（手记 §117–130）

| # | 项 | 状态 | 证据 |
|---|---|---|---|
| 1 | 正式产品化 | ✅ | 默认 F1-v2 + B4；producer/start_dev 接线 |
| 2 | `ℱ₁` 计算方式 | ✅ | Beta-Bernoulli → Hawkes v2（ECE .0030） |
| 3 | 学习行为工程化 | ✅ | Tier-1 剪枝 + 新增 2 类 + 活体 |
| 4 | 架构独立 | ✅ | B4 独立进程（共享环 + 双缓冲快照 + 看护） |
| 5 | `X*` 逼近度 | ⚠️ | O5：v2 +51.4%/+62.0%（v5 合成估计；live 无 oracle） |
| 6 | 性能可测 | ✅ | p99 中位 1.08× / 合并 1.11× 原生；p50/p999/吞吐更优；学习进程 CPU 97%/RSS 27.6MB |
| 7 | 稀疏 | ✅ | `E[p]` 2–7%；实测 p≈2% |
| 8 | 完整接线 | ⚠️ | 后台+producer+回合起点 PASS；**UI 回滚差 `allow_partial` 一项（Cherry 写面）** |
| 9 | 通道 A + 红队 | ✅ | 真实通道 A 28/28；红队 24/24；MDLT P0–P3 PASS |

## 3 剩余的两条（都在 Cherry/模块8 写面，非本支线）

1. **UI 回滚不下发 `allow_partial`**：`MessageMenubar.tsx:560`、`useMessageOperations.ts:856`。
   建议：撤销到检查点时携带 `allow_partial=true` 且 `actor=human`（或 UI 显式提示"部分覆盖"并让人类确认）。
   **影响**：不回滚时 UI 永远 `no_safe_checkpoint`；核心层已证明可回滚。
2. **Electron 主进程走系统代理**：`NO_PROXY` 对 Electron net 不生效（`net::ERR_PROXY_CONNECTION_FAILED`）。
   建议：Cherry `index.ts` 早段 env 门控 `app.commandLine.appendSwitch('no-proxy-server')`，或 `start_dev` dev spawn 追加 `-- --no-proxy-server`。
   **影响**：死代理环境下主进程无法把 madoka 切到 eureka（本支线已用私有栈 `NO_PROXY` 绕过 Python 侧）。

## 4 登记残余（不阻断）

- 跨会话密度、人类回合起点在**共享核转发路径**上的端到端（本轮用 `message.user` 代理，共享核 `session.idle` 不转发）。
- 弱内存序移植（x86 TSO）；`STALE_MAX` 长周期标定；attestation 轮转。
- 真实回合样本少；`dur_anom`/S6 未触发。
- 共享核/桥当前 DOWN（他方 lease 失效），本轮全部用私有栈；未重启共享面。

## 5 一句话

**核心系统（策略/架构/接线/失败兜底/性能/通道A/红队）已收口；GUI 链路除"UI 回滚参数"与"Electron 代理"两条 Cherry 侧补丁外均已验通。**
