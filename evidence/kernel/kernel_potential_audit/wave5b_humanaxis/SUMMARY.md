# wave5b_humanaxis（v2 复跑）· 三栈真实 Cherry UI 端到端测量

> 窗口：2026-11-19 08:06–09:05（本地）。只读产品：未改 `modules/**`、`public/**`、`cherry-studio-v1.9/**`、`final/REPORT.*`。
> 执行编排：`rig/orchestrate.py`（单次 shell 调用内 boot→采样），每个测量 case 仍经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`。

## 0. 结论（先行）

**本轮仍未取得任何人类可见端点数值。** 本次不再是资源门，而是**送信链未产生可见回合**：

| 栈 | 状态 | 关键事实 |
|---|---|---|
| S1（旧核 + Madoka ON） | **BLOCKED(turn_not_observable)** | 栈成功 boot；真实 UI 发送已落在 textarea 并触发 Enter；60s 内**无 assistant 可见文本、无停止按钮、observer 仅 1–4 次 mutation**；3 次 warmup 全部无回合。 |
| S0（旧核 + Madoka OFF） | **UNDECIDABLE（未采样）** | 需在 S1 实例上经真实 UI 关 Madoka；S1 送信链未通，未进入 S0。 |
| S2（新核 prokaryon + Madoka ON） | **UNDECIDABLE（未尝试）** | 预算耗尽；私有 prokaryon 栈需独立 boot + 送信链验证。 |

> 按纪律：BLOCKED / UNDECIDABLE **不得写成 0 或绿**；0/189 样本，不计算 p50/p95，不给差值。

## 1. 已确认可复核的事实

1. **旧核外置 @24096 成功**：`GET /agent` 200，19 个 agent，含 `eureka`；config 采用
   `wave5a_clock/rig/old-config/opencode/opencode.json`（`Cherry-deepseek/deepseek-flash`），`old_config_used=true`。
2. **SI dev 栈成功 boot**：vite 25173 / CDP 29333 / api 43333 / bridge 28770 全部 LISTENING；
   bridge sidecar `kernelBaseUrl=http://127.0.0.1:24096`（无 4096 漂移）。
3. **UI 前置成立**：`#/agents`、`store` 可读、`madokaEnabled=true`、`madokaState=eureka`、textarea≥1；
   in-page MutationObserver 安装成功且**器械自检 probe_mutations=3>0**。
4. **真实 UI 注入已发生**：native setter + `input` + `Enter` 均返回 `sent:true`，并记录 `sendT`（performance.now）。
5. **但回合不可观测**：每次 60s 窗口内 `firstText=null`、`stopNow=0`、`stopSeen=false`、`mutations=1–4`；
   assistant 节点数不增；H4 的停止按钮从未出现（无运行中回合可点）。
6. **bridge 侧并非完全无会话**：`bridge.log` 显示对内核 `GET /session/status` 200 并轮询
   `ses_edabe1044ffear7vmRygzlTXXR`；说明“内核 0 会话”是**本探针 `/session` 形状假设（list）导致的 D-T1 读数缺陷**，不据此判产品红/绿。
7. **渲染层日志存在送信链异常线索**：`Agent session history unavailable … fetch-error`
   （`start_dev` 日志 08:17:54；发生在发送之前，指向 UI 会话↔核会话绑定/取数路径）。

## 2. 端点结果表（全部不可判定）

| 栈 | H1 p50/p95 | H2 p50/p95 | H4 p50/p95 | H3 逐轮 |
|---|---|---|---|---|
| S1 | — | — | — | — |
| S0 | — | — | — | — |
| S2 | — | — | — | — |

- S1−S0、S2−S1：**UNDECIDABLE**（无样本）。
- H4 vs F34 `D_total`：端点定义同义（`t_ui − t_click`，点击真实 UI 停止 → 渲染层 settled），但两侧均无数值；
  `final/REPORT.md` 亦记 F34 侧为 UNDECIDABLE/pending。**本轮未补齐。**

## 3. 本轮新增的器械/环境事实（D-T 类，非产品判定）

1. **D-T2 shell 调用边界会清掉上一命令的 detached 栈**（实证）：
   同一 shell 调用内 keeper 启动的 dev 存活并连续 80s 通过 vite/cdp/api 探活；
   下一次 shell 调用开始时 dev 树（start_dev/electron/node）在数秒内消失（无退出日志、无崩溃行）。
   ⇒ boot 与采样必须在**同一次 shell 调用**内完成（`rig/orchestrate.py` 即为此设计）。
2. **D-T2 PID 复用**：launcher 退出后其 PID 被后续 F40 case 进程复用，adapter 以父子树清理时**误杀 dev 树**；
   ⇒ 以 `--keep` keeper 作为常驻真实父进程（本轮已落地）。
3. **D-T2 资源门误判**：launcher 作为 adapter 子进程时，electron-vite 构建树 RSS 峰值 1193MB > 1024MB，
   被 `BLOCKED(resource_rss_high)`；⇒ 拆分 boot（`--no-wait`/`--keep`）与测量。
4. **D-T1（本探针）**：`kernel_probe` 假设 `/session` 返回数组；实际可能为对象 ⇒ count 读数不可用（已标注，未用于判绿/红）。

## 4. 未闭合（明确剩余）

- S1 送信链定位：为何 Enter 后 60s 无 assistant 文本/停止按钮（重点核对 UI 会话↔核会话绑定与
  `fetch-error`；建议先点选明确 agent 卡片 + 新建会话成功（activeSessionId 变化）再发送）。
- H1/H2/H3/H4 三栈各 21 样本：0/189。
- S0 真实 UI 关 Madoka：未执行。
- S2 prokaryon 私有栈：未 boot。

## 5. 可复用资产（本轮产出）

- `launch/launch_stack_v2.py`：S1/S2 启动（XDG 隔离、old-config、私有 prokaryon 端口/truth DB、`--keep` keeper、`--no-wait`）。
- `rig/probe_ui.py`：CDP/MDLT 采样器（H1/H2/H3/H4，in-page MutationObserver、真实鼠标 STOP、code wall、progress heartbeat、red-first/器械自检字段）。
- `rig/wait_stack.py`、`rig/stop_stack.py`、`rig/orchestrate.py`、`rig/summarize.py`。
- F40 证据：`launch/f40_v2_s1*`、`f40_runs/**`、`smoke_s1*`。

## 6. 清理

`cleanup.json`：24096/25173/29333/43333/28770 全部 FREE；共享 4096/8770/23336/23333/dev-68 未触碰。
