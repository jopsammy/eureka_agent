# R16.6 — D_total 攻坚与 D_DOM 根因补刀 · 报告（续跑后）

> 执行线程（group lead）报告。**不是 R17、不是产品闭合。**
> 权威：`.trae/documents/20261119_模块0_R16_6_Dtotal攻坚与D_DOM根因补刀指导.md`（§0 为准）
> 四锚：`.trae/specs/r16_6-dtotal-ddom-causal/`
> 生成：2026-11-19 16:12 (+08:00)

---

## 0. 结论先行（首屏）

| 项 | 值 |
|---|---:|
| **可信 `D_total`（代表树，产品 KPI）** | **NOT MEASURED — `null`** |
| 状态 | **`UNDECIDABLE`** |
| 代表树 `D_total` attempted / valid | **5 / 0** |
| 代表树实测规模 | **`node_count=12` / `label_count=6`（H-T 门 PASS）** |
| micro 2-node pilot（**非产品基线**） | OFF n=7 p50 **599.9**；ON n=7 p50 **417.2**；identity max **0.0ms** |
| C2 delta | `null`（未取得 paired） |
| paint / H-A·H-B | `UNDECIDABLE`（B1d 未跑；pilot 的 post-MO gap ≈227.6ms 只是器械观察） |
| R17 | **`NO_GO`** |

**一句话**：器械全部就绪、代表树能渲染到 12 nodes / 6 labels、micro pilot 跑通；但「在既有代表树 root 上注入新委派子节点并在 UI 中锚定」这一跳在 live 上失败（kernel child 已 busy，UI 15s 内 anchor=0），因此没有代表树样本，产品 KPI 仍不可判定。**不写 PASS。**

---

## 1. 本轮完成与阻断

### 1.1 崩溃恢复（已完成）

- 15 个零填充文件（含 `c0on_c08` 的 case/instr/instrument/truth/timeline/frames、`blocked.json`、`state_r166.json`、preflight、ring、trace）已**原样隔离**到 `test_reports/r16_6/partial_crash/**` + `MANIFEST.json`。
- `c08` 标 `valid=false / reason=system_crash_zero_fill`，不计分母、不重跑同号。
- **没有把任何零填充值改写成 0**；micro 8 个 crash 前 valid 样本 + 本轮新增 6 个 = **14 valid** 全部保留。

### 1.2 micro 2-node pilot（PASS，仅器械）

| 臂 | attempted | valid | `D_total` p50 | `D_DOM_MO` p50 | `A_main` p50 | `B_render` p50 | `D_commit` p50 |
|---|---:|---:|---:|---:|---:|---:|---:|
| C0-OFF | 10 | 7 | 599.9 | 259.5 | 123.3 | 412.9 | 177.9 |
| C0-ON | 11 | 7 | 417.2 | 181.1 | 110.1 | 345.3 | 180.1 |

- identity `max abs err = 0.0ms`；`node_count=2 / label_count=1` 恒定。
- observer ON/OFF p50 差 **−182.7ms**（>15ms）⇒ 按 H-O **OFF 为基线**；该差与暖机/时序混淆，不作因果。
- invalid 7：STALL×5（renderer 启动期 CDP connect 卡）、`route_mismatch`×1、`UNDECIDABLE`×1；`c08` 崩溃已隔离。

### 1.3 代表树（H-T）：门 PASS，测量链未闭合

| 项 | 值 |
|---|---|
| fixture | `fixture/rep_tree_trim/userData/Data/agents.db`（12 sessions，真实产品子树，未改源库） |
| root | `session_1793630831973_zltz278vw`（6 个 depth-1 分支 / 12 节点 / depth 3） |
| db sha256 | `a6f1ae48c04289508e1ba4e85bbf2156f253c76cdac5eef67e3619638ce80443` |
| 实测 | `node_count=12`、`label_count=6`（集群全屏后）、gate `node≥10 ∧ label≥2 = PASS` |
| 注入 | kernel child `ses_np6tpe4dpa4tyxdi3532obpy` 已创建且 `busy` |
| 失败 | UI 15s 内无该 child 的集群节点（`ui_anchor_zero_no_render_defect_claim`）→ `t_commit/t_ui` 全 null |

**器械自检不成立 ⇒ 该案 `UNDECIDABLE`（不是产品红）。**
另记录一条环境事实：该实例的**侧栏会话列表被持久化状态污染**（显示 12 个今日 micro 会话 id），与 `agents.db`（12 个 11-02 树会话）不一致；已清 `IndexedDB/Local Storage/Session Storage` 仍复现，说明列表另有持久源。这不影响「boot 自动选中代表树 root」（集群树头显示 11 个委派节点），但**使侧栏点击激活路径不可依赖**，故改为「集群 root 节点已存在即视为已激活」。

### 1.4 代表树各批

| 批次 | attempted | valid | 状态 |
|---|---:|---:|---|
| B1a C0-OFF/C0-ON | 7 / 0 | 0 | `BLOCKED(representative_tree_anchor_ui_zero ? ?? node_count=2 ???)` |
| B1b | 0（含于 B1a） | 0 | `UNDECIDABLE` |
| B1c | — | — | 仅 micro pilot 可分层 |
| B1d PAINT-IND | 0 | 0 | `NOT_RUN` |
| B1e C2 vs C0 | 0 | 0 | `NOT_RUN` |
| B1f INSTR | 0 | 0 | `NOT_RUN` |
| C0 storm | 0 | 0 | `NOT_RUN` |

---

## 2. 已就绪（可直接续跑）

- **harness**：offset 69 / dev-69 / 专用 bridge **8780** / 隔离 kernel 23341；observer OFF/ON、`t_paint_ind`、INSTR、`--synthetic-postmo`、fixture 臂（rep/micro）、`--root-mode existing|new` + `--root-session-id` + `--cluster-fullscreen`。redfirst `ok=true`、selftest `ok=true`（17 项）、fixture_arm_selftest `ok=true`。
- **C2**（H-2，default OFF）：`readR166C2` / `subscribePerNode` / `notifyCoalesced`，readback 7/7，新增类型错误 0。
- **fixture**：`rep_tree_trim`（12 sessions，真实树）与 `micro_2node`（2 nodes）；manifest/verify/recon/selfcheck 齐。
- **本轮对 harness 的 3 处 live 级修正**（均在 `test_reports/r16_6/_harness/**`）：
  1. `raise Blocked(...)` → 结构化 `BLOCKED` 返回（原会 NameError）；
  2. 既有 root 激活：面板打开后若 `[data-cluster-node=<root>]` 已存在，则视为已激活（不依赖被污染的侧栏）；
  3. 集群全屏读回接受实际 affordance（`紧凑/回到`）并以 `label_count≥2` 为决定性见证。

---

## 3. 共享面 / 清理

- 系统崩溃后共享 **kernel 23336 / bridge 8770 均 DOWN**（15:00 观察），**未由 R16.6 启动或重启**（TSL：不擅自起共享）。
- R16.6 专用栈逐次起停：停止后 **5242/9402/23402/8780/23341 全 FREE**，`residue=[]`。
- 未写 `public/` / 主进程 / 桥 / 核 / `current-note.md`；未改产品默认值（nplus ON）。

---

## 4. 人类裁决（H-U5）

代表树测量链的断点在「既有 root 注入后新 child 的 UI 可见性/出现时延」：

| 选项 | 含义 |
|---|---|
| **A（推荐）** | 继续排查：镜像登记延迟 / 回合场景过滤（当前回合 vs 归档）/ 全屏场景切换；可加 anchor 预算与诊断，不改产品 |
| B | 改用「新 root + 现场生成多级子代理」的代表树（真实但非预置 fixture），每案 setup 更慢、树型不完全可控 |
| C | 用 2-node pilot 当 R16.6 基线并声明外推边界（与 H-T 冲突，不建议） |

---

## 5. 到 300ms 的差距

`UNDECIDABLE` —— 没有代表树可信 `D_total`，不做差距估算。

## 6. 纪律自检

- F40 唯一入口；单案 ≤120s / 批 ≤300s / stall ≤30s；finally 清场（全端口 FREE）。
- 红先证 + 器械自检 + 四值：未成立观测一律 `UNDECIDABLE`，未写 PASS。
- 不 retry 同号（c950→c954 均为新号）；invalid 不计分母；clean/storm 未混。
- G2 = N/A（执行线程不写 `current-note.md`）。
