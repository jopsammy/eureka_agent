# SUMMARY · f34 C-f34-3 Cherry 主行动 / TerminalRecord（2026-11-04）

## 一句话

真实 Cherry dev-40 + F34E main-action + 受控 provider 挂起下：**guard 作用域根（Cherry task child）取得 main-action TerminalRecord 四路同帧样本**；**eureka root 路径被产品结构阻断**（§5.5 无祖先 403 + R-M13-21 无 parent 不产 record）。**C-f34-3 未闭合**。

## 1. 样本是否成立 + 四路同帧

**成立（仅 guard 作用域根）**：

| 四路 | frameId |
|---|---|
| `result.terminalAttribution.record.frameId` | `trm_d0a95a5f-b4bf-4b22-b655-3c0d2bffdf4e` |
| `result.terminal.frameId` | `trm_d0a95a5f-b4bf-4b22-b655-3c0d2bffdf4e` |
| `cancelReason.terminal.frameId` | `trm_d0a95a5f-b4bf-4b22-b655-3c0d2bffdf4e` |
| 核 DB 父 task part `metadata.cancelReason.terminal.frameId` | `trm_d0a95a5f-b4bf-4b22-b655-3c0d2bffdf4e` |

- `record = {actor: guard, state: failed, cause: arbitrated}`、`mismatch=false`
- `terminatedBy=cherry_main_action`、`terminationPath=main_action`、`main_action_fallback` 无
- 目标：`ses_e5a04d198ffe6dp2nqhmG3KUaE`（Cherry `session_1793786064527_45bavbe1u`，parent `session_1793786055431_vc577umpu`）
- 核 part：`prt_1a5fb2d2e001K1Z1n2RzvbVukb`（父会话 `ses_e5a04ea13ffeEwQfkVcb5z35sF` 的 `task` part，status=error）
- 起搏：`root_repacing_result.delivered=true`；恢复文本 `F34-CM-RECOVERED`
- DOM 复观测：child `failed/terminated=true`（depth 1），root `succeeded`

**eureka root（未成立，结构阻断）**：

- root strict 达成（treeSilence **10070ms** ≥ 3×3000ms、in-flight 采样全空、busy 观测）
- 主行动 attempt → **403 forbidden**（`actor == target`，§5.5 "非 target 的祖先"）→ kernel-direct `terminatedBy=f34d_hang_guard`
- `result` 无 `record` / `terminal` / `terminalAttribution`（`EurekaAgentService.ts:5782-5784`）
- 起搏 + 根恢复仍成立

## 2. root-auto 四值

| 维度 | 值 | 说明 |
|---|---|---|
| eureka root strict 判定 + 终止 | **PASS** | busy + 无 in-flight + treeSilence≥9000；guard 终止（kernel-direct） |
| 起搏 + 根恢复 | **PASS** | delivered=true；`F34-CM-RECOVERED` |
| **eureka root + main-action TerminalRecord** | **FAIL（结构阻断）** | §5.5 403（无祖先）+ R-M13-21（无 parent 不产 record） |
| guard 作用域根 + main-action TerminalRecord | **PASS** | 四路同帧，见 §1 |
| 零裸 prompt / 父·根 user delta | **PASS** | 目标 bare prompt=0；guard 窗口父/根新增 user=0；仅测试驱动 warm/instruct + synthetic continuation |
| 资源 | **PASS（canonical）** | pre avail 6510MB；两次单案 ≤38.4s；二次复跑 avail<6144 → BLOCKED(resource)（非产品红） |

## 3. C-f34-3 三值

**未闭合**。理由：C-f34-3 的「root-auto」指 eureka 根；该路径的产品结构不允许 main-action TerminalRecord（§5.5 + R-M13-21）。样本 B 只证明 main-action 机制在「guard 作用域根」可用，不能冒充 eureka 根。`CP-f34-2` / `CP-f34-final` 同样 **未闭合**。

## 4. 红先证 / 自检

- `canonical/red_first_cm.json`：**23 组两跑**，RED 全部 `AssertionError`，GREEN 全部通过；`red_green_ok=true`。
- 器械自检 **18/18 true**：事件/心跳 pid、映射 session_*、record frame 在核 DB 与 guard 账本、注入 readback、DOM 复观测命中 2/2、sidecar owner、hung/continuation 上游、config 还原、credential 删除。
- 反例（样本 A）：`root_fallback=403`、`root_record_present=false`、`root_terminatedBy=f34d_hang_guard`。

## 5. 清理 / 资源

- dev-40 精确 PID 清理（launcher 27324 后代：electron main 34808 / vite node 2720 / esbuild 33336 等；未 /T、未按名）。
- 端口 5213 / 9373 / 23373 **FREE**；1234 FREE。
- 共享核 4096 owner **25096**、共享桥 8770 owner **23416**、人类 Cherry 23333 owner **26436** 前后不变。
- config SHA 精确还原 `76959c135dc1d72afbb281aa9b58a6cd78c6adddf65d8687271001ff8982086c`；临时 credential 删除；私有/共享 sidecar 处理完毕（共享文件仅在 token 自证后清除）。
- 邻支线 dev-34（f28）未触碰（其于 18:04 自行释放）。
- 二次复跑：avail 跌破 6144 → `resource_guard_stop`（BLOCKED(resource)，非产品红），原样留 `resource_blocked_1800/`。

## 6. 闸门包（待上级裁决）

- **需要裁决**：C-f34-3 的「root-auto」是否接受「guard 作用域根」样本（若是，C-f34-3 的条件可显著收窄；若否，保持未闭合并登记 eureka-root 结构边界）。
- **若要求 eureka root 必须有 main-action TerminalRecord**：需人类裁决是否修改产品语义（`EurekaAgentService` 无 parent 时生成 record / §5.5 允许 root 自终止）；本叶未改产品代码。
- **T1/T8**：本批未重跑，维持历史证据口径。
- 证据：`canonical/**`；变更档 `.trae/documents/20261104_模块0_f34Cherry主行动TerminalRecord样本.md`；四锚 append。
