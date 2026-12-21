# F34 防呆（挂起守卫）落实度审计

- 时间：2026-12-02
- 提问：F34 是否完成？机制是什么？是否可靠？有证据吗？红队实机过吗？10 分钟等待命令实机掐断过吗？
- 方法：主线程派 3 个只读取证叶（声明层 / 实现层 / 证据层）+ 主线程脚本脚手架复核关键常量与运行态。全程只读，未启停任何进程，未改产品代码/锚点。
- 召回：G0-zero-mask-meta-discipline-ritual（Zero/lelouch）主线程与三叶均逐节点显式召回。

## 0. 一句话结论

F34 的**会话级无活动仲裁引擎已实现，并有真实实机证据（含红队 + 600s 静默命令被掐断）**；但它是**会话级 abort，不是进程级 kill**，**未接入默认启动/复活链**，默认**看不到当前 prokaryon 23336 核**，且**不存在向 Madoka 申请突破时间墙的审批通道**。因此：program-level 已闭合 ≠ 防呆能力已在当前生产栈常开生效。

## 1. 任务台账（rules-7-a）

| 叶 | 负责 | task_id | 状态 |
|---|---|---|---|
| 声明层 | spec/topology/tasks/checklist/note/ledger 承诺与残余 | `ses_dc9db66b7ffezzEPLSBAwKzuBr` | 已完成 |
| 实现层 | modules/ 代码真实实现、阈值、豁免参数 | `ses_dc9db51e0ffemBa203960zMIUt` | 已完成 |
| 证据层 | test_reports/f34、guardian_* 实机证据 | `ses_dc9db3e67ffeUN5iUvKjVBCjgL` | 已完成 |
| 主线程脚手架 | 关键常量/启动接线/运行态复核 | — | 已完成（只读） |

## 2. 声明层：F34 承诺了什么

- 判据 = **busy 且非 awaiting_human 且整棵子树零活动 ≥ 窗口**，不是「运行总时长」。
- 默认窗口 15min；覆盖一切子会话类型；信号源 = 核 SSE 主 / 桥 SSE 备 / DB 兜底。
- 动作 = **只 abort（禁 delete）+ 上级结构化取消原因**；核不可达 → fail-closed 不决策。
- 根策略：连续 3×window 无活动且无 in-flight → 提示 + 自动终止 + 自动起搏。
- **明确不覆盖进程级终止**（归 f36）；「abort 对悬挂工具/子进程的实际收割」= 未闭合残余 D-U3。
- 2026-11-24 program-level 闭合，**明示不宣称整体通过**；CP-f34-2 / CP-f34-final 不闭合。
- per-task 豁免参数 = `hangWindow`（自填 + N7 审计），不是审批门。

## 3. 实现层：真实代码与阈值

| 层 | 判定条件 | 默认阈值 | 处置 | 位置 |
|---|---|---|---|---|
| bash 工具 | 墙钟超时 | 300s（env `EUREKA_BASH_TIMEOUT_S`；tool 入参 `timeout` 可覆写） | `proc.kill()` 直接进程 + `bash_timeout` | `builtin_tools.py:448,937-945,997-1002` |
| task 同步臂 | child 未终态超时 | 600s（async 默认不等待） | `interrupt(child)` + `task_timeout` | `builtin_tools.py:455,1175-1204,1297-1305` |
| turn 安全阀 | 无新输出 | 900s | cancel/halt → failed | `config.py:116`；`execution.py:1611-1630` |
| turn 安全阀 | 单 run 墙钟 | 7200s | 同上 | `config.py:118` |
| lease | 心跳过期 | TTL 30s / interval 2.5s | cancel/halt + `lease_expired` 回收 | `execution.py:79-101`；`event/lease.py:35` |
| f34 守卫 | 子树静默 | 15min（tick 5s / grace 30s / confirm 5s） | 核 `terminate` + idle 确认 | `f34_hang_guard.py:85-92,1630-1662,1902-2053` |
| 桥上游 | 核 HTTP 读超时 | 300s | 504 `BRIDGE_UPSTREAM_TIMEOUT` | `u0_kernel_adapter.py:621-624` |
| 桥帧停流 | 整条流静默 | 30s（流有心跳则不判） | `kernel_frame_stall` | `u0_http_bridge.py:3698,9471-9499` |
| 核看护 | 健康探测失败 | 1s/0.75s/3s，3 次 | 重启；失败 quiesce；`taskkill /T` | `kernel_guardian.py:130-141,271-286` |

## 4. 关键落地缺口（已证实）

1. **未接入默认启动**：`start_dev.py` / `u0_bridge_standalone.py` 无 `f34_hang_guard` 引用；只有 standalone 脚本与测试。
2. **当前运行态无 f34 进程**（2026-12-02 实测）：23336/8770/8779 在听，无 `f34*` python 进程。
3. **默认看不到当前核**：`DEFAULT_LEASE_PATH = data/logs/kernel_instance.json`、`CANONICAL_PORT = 4096`；代码无 `23336`/`prokaryon`。当前核 23336 的 lease 在 `test_reports/logs/prokaryon_kernel_*.json`。G2 审计（2026-11-20）结论：f34 对 23336 不可达。
4. **启动面 D7（f34 挂起守卫入复活链）/ D8（OS 自启）已被人类裁决暂缓**：`current-note.md:160` B8。
5. **无 Madoka 审批式破墙**：`governance_submit` 无 timeout/deadline 豁免类型；现有豁免 = `hangWindow` 自声明 + N7 审计、env 覆写、bash tool 入参 `timeout`（模型自填）。
6. **进程树不保证收割**：`proc.kill()` 只杀直接句柄，无 JobObject / `taskkill /T`；D-U3 未闭合。
7. **「仍在输出但语义卡死」不判**：桥 SSE 心跳存活即算 alive；只剩 prokaryon 7200s 绝对墙。

## 5. 证据层：实机证据

### 5.1 10 分钟等待命令（真实）

- 路径：`test_reports/f34/w1/clean_20261103/CASE0/result_clean.json`
- 注入命令：`python -c "...Popen([...,'time.sleep(600)'])...; time.sleep(600)"`（600s 静默，孙进程继承 stdout）
- bash 入参 `timeout=700000`（绕过默认 300s）；guard `windowMs=8000`
- 实测：`silenceMs=9259`、`terminated`、`confirmed=true`、`state=idle`；bash part `interrupted=true` / `Tool execution aborted`；terminal `cause=arbitrated`
- 判定：**真实掐断会话并返回错误**；但（a）窗口被缩到 8s，不是默认 15min；（b）未证明 OS 进程树清零；（c）该快照 `deliveredToParent=false`、`T6 delta` 判 false；（d）未走 F40 唯一入口。

### 5.2 红队攻击防呆系统（真实）

- 路径：`test_reports/f34/w1/redteam_20261104/phaseB/root_strict/result.json`
- 注入：本地 provider 接受请求后永不响应 → 根 busy + 无 in-flight + 事件静默；guard `root-mode strict`
- 结果：`treeSilenceMs=10152 ≥ 9000`、`terminatedBy=f34d_hang_guard`、`cancelReason.source=arbiter`、`repacing.delivered=true`、根恢复 `F34-RT-RECOVERED`、`status=PASS`
- 边界：受控 provider（非真实模型）；真实核 4096 / 桥 8770 / guard / terminate；无 Cherry UI；`--no-main-action`。

### 5.3 其它真实样本

- `test_reports/f34/f34e/live/`、`b6_live/`：真实 eureka 会话 + task + bash `sleep(300)`，guard 终止、父收 cancelReason。
- `test_reports/f34/s_b6_live/t1_run3|t8_run1`：经 F40 adapter，PASS。
- `test_reports/f34/r14_5/`：终止投影延迟 valid n=18，8/18 `D_total≥1400ms`，**FAIL**（这是 stop→UI 投影，不是挂起检测）。
- `test_reports/f34/closeout_package.md`：明确「f34 支线总闭合不可宣称」；C-f34-3/C-f34-4 当时未达成。

## 6. 三值结论

| 问题 | 结论 |
|---|---|
| F34 机制是否存在 | **已证实**（代码 + 实机） |
| 红队实机攻击过 | **已证实**（受控 provider 边界） |
| 10 分钟命令实机掐断过 | **已证实**（8s 窗口、会话级、进程树未证） |
| 当前生产栈常开生效 | **已证实为否**（无进程、未接线、看不到 23336） |
| Madoka 审批破墙 | **已证实不存在** |
| 进程树回收 | **当前不可判定**（D-U3） |

## 7. 建议的下一步（待人类裁决）

- A. 接线：f34 支持 prokaryon lease/23336 + 纳入 start_dev/guardian 复活链（D7 解冻）。
- B. 补齐「审批式破墙」：把 tool timeout / hangWindow 纳入 Madoka 治理裁决，而非模型自填。
- C. 补红队：对 prokaryon 23336 + bash 进程树 + 「持续输出但语义卡死」做对抗样本。
- D. 仅接受现状（program-level 闭合 + accepted residual），不投入修复。
