# f27 · S-B7b CP1/CP2 通道 A 静态重跑证据（contract 2.0.0 对齐）

> **角色**：S-B7b（f27 CP1/CP2 通道 A 重签叶）。**只跑静态 / 受控机械化测试**：不跑 live、不启 dev、不启停共享核/桥、不改产品码、不写 `public/**` / `current-note.md` / rules / 根 AGENTS。
> **写面**：`.trae/specs/f27-agent-cluster-tree/ledger/**` + `checklist.md` / `note.md` 最小 append + `test_reports/f27/s_b7b/**`。
> **日期**：2026-11-07。
> **闭合声明**：**本包不宣称 CP1 / CP2 / C9 / f27 闭合**，不代签 `[V]`；不把旧 1.x 证据（2026-10-17 `wp-a/**`、`wp-d/**`、旧 V4 CP2）冒充 2.0.0 新证据。本包产出 = **2.0.0 下通道 A 子集的「可重签候选证据」**。

## 四锚已读（强制记录）

| 锚 | 路径 | 读取 |
|---|---|---|
| spec.md | `.trae/specs/f27-agent-cluster-tree/spec.md` | 继承 S-B5/S-B7 全文读取记录（2026-11-07）；本叶定向复核 CP1/CP2/V10.3 段 |
| topology.md | `.trae/specs/f27-agent-cluster-tree/topology.md` | 继承同上；本叶定向复核 WP-A~E 与 R4/V10.3 段 |
| tasks.md | `.trae/specs/f27-agent-cluster-tree/tasks.md` | 继承同上；本叶定向复核 B1/B2、CP1–CP4、R1–R5 段 |
| checklist.md | `.trae/specs/f27-agent-cluster-tree/checklist.md` | 继承同上；本叶定向复核 CP1/CP2 行（L81-82 / L1243-1244） |
| note.md（非第五锚） | `.trae/specs/f27-agent-cluster-tree/note.md` | 定向复核 S-B5/S-B7 append 段 |

读取时间：2026-11-07。另读：`ledger/s_b5_package.md`、`ledger/s_b7_package.md`、`test_reports/_harness/README.md`、`test_reports/f27/{wp-a,wp-b,wp-c,wp-d,r4}/**` 清单与 README、`AGENTS §4.10/§4.13/§4.16`。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 执行入口 | **F40 唯一入口** `test_reports/_harness/test_entry_adapter.py`；全部 case 经适配器，未直跑探针/vitest |
| 时间墙 | case ≤120s、whole ≤300s（`--approved-overrun --approval-ref S-B7b-cp12-static`）；step/stall ≤30s；实测最长 case 14.7s |
| 资源 | 初跑 1024MB 上限触发 `BLOCKED(resource_rss_high)`（重载运行器）；按 §4.13（2026-11-07 人类批准例外）以 `--rss-limit-mb 1536 --approval-ref S-B7b-cp12-static` 复跑；**未再抬高**；各案 avail_min ≥ 9197MB（≥6144），实际 RSS 逐案记录 |
| CP1 通道 A 静态子集 | **PASS**（WP-A 35/35 + WP-D main 65/65 + WP-D hook 11/11 + typecheck web/node rc=0） |
| CP2 通道 A 静态子集 | **PASS**（WP-B 10/10 + WP-C 22/22 + WP-E 8/8 = 40/40；合并单调用尝试 `BLOCKED(resource)` 后按文件拆分） |
| 可重签项 | CP1/CP2 的**通道 A 子集**可作 2.0.0 重签候选证据 |
| 仍不可静态闭合 | CP1/CP2 均需 **live（通道 B MDLT）** + **GN-004 T2**；CP1 WP-D 真实终止、CP2 开树/点进/呼吸均未在本轮 |
| orphan | 全部 case `orphans=[]`；finally 仅按适配器自记录 PID 树清理（`taskkill`），未按名/端口模糊杀 |
| 闭合 | **无**；CP1/CP2/C9/f27 均未闭合 |

---

## 一、CP1（WP-A / WP-D）通道 A 静态重跑

### 1.1 六值/墙/资源矩阵

| case | 组件 | 结果 | 计数 | wall_actual | avail_min(MB) | rss_max(MB) | 证据根 |
|---|---|---|---|---|---|---|---|
| cp1-wpa-clustertree | WP-A `clusterTree.test.ts`（renderer/jsdom，纯函数） | **PASS** | 35/35 | 5.358s | 9849.1 | 1264.773 | `test_reports/f27/s_b7b/cp1_wpa_r1536/**` |
| cp1-wpd-main | WP-D main：`EurekaAgentService.f27ClusterActions` + `sessionStreamIpc.f27ClusterActions` + `preloadActorForward` | **PASS** | 65/65（43+15+7） | 8.525s | 9197.1 | 1364.027 | `test_reports/f27/s_b7b/cp1_wpd_main_r1536/**` |
| cp1-wpd-hook | WP-D hook `useClusterTreeActions.test.tsx`（renderer-browser/chromium） | **PASS** | 11/11 | 4.726s | 9564.8 | 670.508 | `test_reports/f27/s_b7b/cp1_wpd_hook/**` |
| cp1-typecheck-web | `tsgo -p tsconfig.web.json` | **PASS** | rc=0 / 零输出 | 4.742s | 9476.8 | 1155.770 | `test_reports/f27/s_b7b/cp1_typecheck_web_r1536/**` |
| cp1-typecheck-node | `tsgo -p tsconfig.node.json` | **PASS** | rc=0 / 零输出 | 2.653s | 9777.9 | 904.426 | `test_reports/f27/s_b7b/cp1_typecheck_node/**` |

> **保留的诚实 BLOCKED 记录（1024 上限，未计 PASS）**：`cp1_wpa`（rss 1168.773）、`cp1_wpd_main`（rss 1169.441）、`cp1_typecheck_web`（rss 1126.293）均 `BLOCKED(resource_rss_high)`；复跑见上表 r1536 目录。

### 1.2 覆盖到的 2.0.0 面（以现行测试断言为准）

- **WP-A 纯函数层**（与 record schema 解耦）：`buildClusterTree` / `clusterActivity` / `layoutClusterTree` / 分区守恒 / 孤儿 / 环 fail-loud / 大 N（1110 子会话）等，35 用例全绿。
- **WP-D hook 消费面**：`scope=node → subtree` coerce、activity-scoped subtree、`record.affected` 含 target（target 有运行 run 时）、`affectedRuns` 为 run 级权威、`cascade[]` 与 `kernelOnlySessionIds[]` 字段在场、`targetRunId / targetTurnId / targetTurnSource` 投影、缺失 record 时按 state 判定、越权 fail-loud、缺 actor fail-loud、legacy 留言零调用。
- **WP-D 主进程动作段/渠道段/preload**：终止委托/回报、actor 门、subtree activity fail-closed、legacy `cluster-send-parent-message` 仍注册但零委托（2.0.0 未删除）、preload 通道字面与载荷透传。
- **类型面**：web/node 全量 typecheck rc=0（零错误输出）。

### 1.3 CP1 未覆盖 / 依赖（不得静态闭合）

| 缺口 | 性质 | 去向 |
|---|---|---|
| WP-D **真实终止**（真实核/真实会话/subtree 真级联时延、父 user 增量=0、prompt 调用=0 的运行期观测） | **通道 B / live** | offset 实例 MDLT，B7 稳定后；不在本叶 |
| 2.0.0 record 的**生产者全字段**（`cascade[]`/`kernelOnlySessionIds[]`/`targetTurn*` 在真实链路的取值） | live 证据补充 | 契约/生产方式以上游 f39 与真实链路为准 |
| CP1 检查点**重签审查** | **GN-004 T2** | 主线程调度；本叶不自签 |
| 1.x 旧证据（`wp-a/**`、`wp-d/**` 2026-10-17） | 仅历史 | 已由本叶 2.0.0 重跑取代为候选 |

> 结论：CP1 的**通道 A 静态子集 = 可重签候选（PASS）**；CP1 **本身仍未闭合**（缺 live + GN-004）。

---

## 二、CP2（WP-B / WP-C / WP-E browser 合并批）通道 A 静态重跑

### 2.1 六值/墙/资源矩阵

| case | 组件 | 结果 | 计数 | wall_actual | avail_min(MB) | rss_max(MB) | 证据根 |
|---|---|---|---|---|---|---|---|
| cp2-wpb-panel | WP-B `ClusterTreePanel.f27b1.test.tsx` | **PASS** | 10/10 | 6.310s | 9928.4 | 862.258 | `test_reports/f27/s_b7b/cp2_wpb/**` |
| cp2-wpc-trigger | WP-C `ClusterTreeTrigger.test.tsx` | **PASS** | 22/22 | 14.724s | 9391.9 | 1450.965 | `test_reports/f27/s_b7b/cp2_wpc/**` |
| cp2-wpe-viewport | WP-E `ClusterTreeViewport.f27e.test.tsx` | **PASS** | 8/8 | 4.739s | 10103.0 | 698.305 | `test_reports/f27/s_b7b/cp2_wpe/**` |
| cp2-wpbce-browser（合并单调用尝试） | WP-B+WP-C+WP-E 同一 vitest 调用 | **BLOCKED(resource)** | 已执行 WP-E 8 + WP-B 10 后被杀 | 12.696s | 9184.4 | 1539.508 | `test_reports/f27/s_b7b/cp2_wpbce/**` |

> **合并批处理说明（D-T4 · 负载敏感，非产品红）**：三文件单调用峰值 **1539.5MB**，越 `--rss-limit-mb 1536` 上限 3.5MB 被适配器终止；按「不得再抬高」纪律**未抬限**，改为**同 1536 上限、按文件分跑**，union = 40/40 PASS。这是资源门行为，**不判产品红/绿**，也不改写为 PASS 合并计数。

### 2.2 覆盖到的面

- **WP-B**：整树渲染（DOM 节点数 = VM 节点数）、根=主会话、状态桶、统计行 `data-*` 与 VM `stats` 一致、点击深层 `navChain`、宿主 `onNavigate` 接管不双发、仅根/空树/孤儿边界。
- **WP-C**：入口呼吸 data-attr、点击开关、阈值边界（真实 `clusterActivity`）、面板 C2 props 注入、Entry 由真实 `subagentStateRegistry` 驱动转呼吸、状态对账（含 R8 E3 hostDetail）。
- **WP-E**：大 N（N=1001）DOM 节点数受窗口上限约束、滚动窗推进、`count+omitted===total` 显式、空/单节点边界、窗口纯函数稳定；本轮实测 `N=1001 windowLimit=40 domNodes=40 mountMs=8.90/13.60 scrollUpdateMs=11.00/14.70`（仅记录，不预设性能通过）。

### 2.3 CP2 未覆盖 / 依赖（不得静态闭合）

| 缺口 | 性质 | 去向 |
|---|---|---|
| 开树 / 点击聚焦+开卡 / 「跳转会话」真实 `session_id` / 入口呼吸的**运行期行为链** | **通道 B / live（MDLT）** | 注入委派 → 开树 → 点击聚焦/开卡 → 真实跳转 → 入口呼吸；不在本叶 |
| V10.3 视觉重基线（R4/R5 视觉批的通道 A 重跑；本合并批 ≠ R4 20 文件/228） | 独立静态批 | 属 R4/R5 面，本叶**未纳入**；不得把本批 40/40 当作 R4 V10.3 视觉基线 |
| 呼吸阈值 `[V]`（价值判断） | 人类 `[V]` + GN-004 | 已由 checklist 登记待裁，本叶不代签 |
| CP2 检查点重签审查 | **GN-004 T2** | 主线程调度；本叶不自签 |
| 旧 V4 CP2「已闭合」（2026-10-22）、旧 F4 留言命中 | 仅历史/违规证据 | 不得作 2.0.0 证据 |

> 结论：CP2 的**通道 A 静态子集（WP-B/C/E）= 可重签候选（PASS）**；CP2 **本身仍未闭合**（缺通道 B live + GN-004；R4/V10.3 视觉基线另批）。

---

## 三、可重签项 / live / GN-004 依赖

| CP | 本轮可重签（静态通道 A） | 仍需 live（通道 B） | 仍需 GN-004 | 不得冒充 |
|---|---|---|---|---|
| **CP1** | WP-A 35/35、WP-D main 65/65、WP-D hook 11/11、typecheck web/node rc=0 | WP-D 真实终止 MDLT（偏移实例，B7 稳定后） | T2 | 2026-10-17 `wp-a/**`、`wp-d/**`（1.0.0） |
| **CP2** | WP-B 10/10、WP-C 22/22、WP-E 8/8（union 40/40） | 开树 / 点击聚焦+开卡 / 真实 `session_id` 跳转 / 入口呼吸 MDLT | T2 | 旧 V4 CP2、旧 F4 留言命中；R4/R5 V10.3 视觉基线另批 |

---

## 四、资源 / wall / finally（本叶执行事实）

| 项 | 值 |
|---|---|
| 叶类型 | 静态/受控机械化测试（通道 A）；**未跑 live、未启 dev、未启停共享核 4096 / 桥 8770、未改产品码、未写 `public/**` / `current-note.md` / rules / 根 AGENTS** |
| 唯一入口 | `test_reports/_harness/test_entry_adapter.py`；全部 case 经适配器 |
| 时间墙 | case 120s / whole 300s（`approved-overrun`，ref=`S-B7b-cp12-static`）；step/stall 30s；**最长 case 14.724s**；PASS case wall 合计 ≈ 51.8s；无 TIMEOUT / STALL |
| 资源门 | 初跑 1024 上限 `BLOCKED(resource)`；按 §4.13 重载运行器例外以 1536 复跑（未再高）；各 PASS case avail_min ≥ 9197.1MB（≥6144），rss_max ≤ 1450.965MB（<1536） |
| finally / orphan | 全部 case `orphans=[]`；只按适配器记录 PID 树 `taskkill /T /F`；未按名/端口模糊杀，未触碰他路 dev / 共享核 / 桥 / 人类 Cherry |
| 写面 | `ledger/s_b7b_cp12_brief.md`（本文件）+ `checklist.md` / `note.md` 最小 append + `test_reports/f27/s_b7b/**` 证据 |
| 回退 | 删除本文件 / 还原 checklist、note 的 2026-11-07 S-B7b append 段 / 删除 `test_reports/f27/s_b7b/**`；无产品 / 契约 / 共享面副作用 |
| 闭合 | **无**；CP1 / CP2 / C9 / f27 均未闭合 |

---

## 五、三段交接（rules-5）

### (1) 工程过程

1. 读全 f27 四锚 + note + `s_b5_package` / `s_b7_package` + F40 README。
2. 核对现有 WP-A/B/C/D/E 测试与 2.0.0 产品投影（hook 已 coerce node→subtree；record run 级字段已入 fixture）。
3. 经 F40 逐案重跑：WP-A → WP-D main → WP-D hook → typecheck web/node → CP2 WP-C/WP-B/WP-E（合并单调用先资源阻断，后按文件拆分）。
4. 落证据 `test_reports/f27/s_b7b/**`；append checklist / note；产出本 brief。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| CP1 通道 A 静态子集 | **可重签候选 = PASS（本叶）** |
| CP1 整体 | **未闭合**（缺 WP-D live + GN-004 T2） |
| CP2 通道 A 静态子集 | **可重签候选 = PASS（本叶）** |
| CP2 整体 | **未闭合**（缺通道 B live + GN-004 T2；R4/V10.3 视觉基线另批） |
| C9 / f27 | **未闭合、不可终签** |

### (3) 最终结果 / 接续入口

- **结论**：在 contract 2.0.0 下，CP1/CP2 的**可静态执行通道 A 子集全部 PASS**（CP1：35+65+11 + typecheck 0；CP2：10+22+8 = 40）。这些可作为 2.0.0 重签**候选证据**，但**不能**单独闭合 CP1/CP2。
- **接续入口（按序）**：
  1. GN-004 T2 复核本轮通道 A 证据（CP1/CP2 分别）。
  2. CP1 WP-D 真实终止 MDLT + CP2 开树/点进/呼吸 MDLT（B7 稳定后；offset 实例；F40）。
  3. CP2 的 R4/R5 V10.3 视觉基线通道 A 重跑（独立批）。
- **不得**：以本包宣称 CP1/CP2/C9/f27 闭合；把本批 40/40 当 R4 V10.3 视觉基线；把 1.x 旧证据冒充 2.0.0。

---

*S-B7b（f27 CP1/CP2 通道 A 重签叶）| 2026-11-07 | 未跑 live / 未启 dev / 未改产品码 / 未碰共享面 / 未写 public | 不自宣闭合*
