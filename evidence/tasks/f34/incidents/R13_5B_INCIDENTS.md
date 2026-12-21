# R13.5b 事故记录（R13.5c 追记）

> 记录对象：R13.5b campaign（2026-11-13/14）中发生的事故与过程违规。R13.5c 追记根因与防线。
> 纪律基线：AGENTS §4.13 / §4.16（代码级时间墙、≤5 min 单轮）、§4.15（多开并行、资源护栏）、rules-6（先文档后改码）。
> R13.5c 本轮**未运行新的 live case**，因此无新增墙值；见 §7。

## 1. 片墙超时（P0-1，第一等工程事故）

| 项 | 事实 |
|---|---|
| 现象 | live 四片 wall = **377.2 / 386.7 / 389.7 / 445.6 s**，全部 > 300 s 整片上限 |
| 分片 | 5 + 5 + 5 + 6 case（21 样本 + 1 smoke） |
| 单案 | 每个 F40 case 仍 ≤120 s |
| 证据 | `r13_5b/analysis/run_slices.json`、`summary.json` `slice_wall_violation=true` |

**根因**：适配器/编排把「整片」定义为一次 dev 栈生命周期内的 5–6 个 case 串行；单案墙（≤120 s）成立，但**整片聚合**未设 300 s 硬墙与投影检查，导致整片越墙。
（附：每案含 warmup + 注入 + 采样 + 冷却，单案 60–90 s；5–6 案必然 >300 s。）

**防线（R13.5c 起强制）**：
1. **每片最多 3 个 case**；整片适配器 `whole=300 s`，超墙即 `TIMEOUT`，不得续跑。
2. 开跑前做**投影**：`预计 = boot + Σcase_est + cleanup`；>300 s ⇒ 拆片/缩样本，不得开跑。
3. 代码级 watchdog + `stall=30 s`；固定轮询不得作等待手段。
4. 片墙值随证据落 `time_wall.json`；缺证据不得 PASS。

**R13.5c 状态**：未跑新 live case ⇒ 无片墙；上述规则作为后续 live 的准入条件。

## 2. `EurekaAgentService.ts` 编码事故（P0，取证保留）

| 项 | 事实 |
|---|---|
| 现象 | 批量替换 `pollBusy:` 时使用 PowerShell `Get-Content`/`Set-Content` 未显式 UTF-8 ⇒ UTF-8→CP936 mojibake，并丢失部分 ASCII 分隔符 |
| 影响 | 文件不可直接修复；R13.5b 插桩与既有链路受损 |
| 恢复 | 从 `test_reports/f34/w3i/f02deep4/pre_edit_snapshot/EurekaAgentService.ts.pre`（2026-11-09 02:59，有效 UTF-8）恢复，重加 R10 WP4 + R13.5b 插桩 |
| 取证 | 损坏件保留 `r13_5b/incident/EurekaAgentService.corrupted.ts`（不参与结论） |
| 差异 | 恢复基座**不含 O2**（2026-11-09 第五轮）；**O3 已重放**；R9 阶段日志缺失，以 `F02R9B` 替代 |

**根因**：文本批量替换未走编码安全通道；Windows 默认 ANSI（CP936）回写破坏 UTF-8。
**防线**：
1. 任何文本批量替换必须用 `edit` 工具或 Python `open(..., encoding='utf-8')`；**禁止**无 `-Encoding UTF8` 的 PowerShell 文本 cmdlet。
2. 改前快照 + SHA256；改后校验 CJK 计数与 `?`=0（或 U+FFFD=0）。
3. 保护文件（cherry 主进程）改动走 s0401 闸门 + rules-6 变更档。

## 3. O2 未重放（恢复残余）

| 项 | 事实 |
|---|---|
| O3 | 已重放并保留（`kernelConfirmedCancelled`，`EurekaAgentService.ts:6638/7520/7592`） |
| O2 | **未重放**：`kernelTreeDescendants` 在 `EurekaAgentService.ts:6595` 串行 await，早于 `stopGovernanceChild:6621` |
| 影响 | 产品路径 `node→subtree`（`useClusterTreeActions.ts:424`）使单 tier 也走 subtree 块；O2 的树枚举落在 `decide_to_kind` 内 |
| 判定 | O2 对 A_main 的 delta = `UNDECIDABLE`（枚举耗时未单独插桩）；A_main 绝对值口径 = **pre-O2** |

**防线**：跨轮比较必须标注 O2 口径；重放需 red-first + typecheck + live A/B（见 `r13_5c/gaps/o2_replay.md`）。

## 4. F40 smoke gate 装置缺陷（D-T2）

| 项 | 事实 |
|---|---|
| 现象 | `p10_child_check.py` 未复制到 r13_5b 运行目录 ⇒ smoke gate `BLOCKED(script_not_found)` |
| 处置 | 正式运行以 `--skip-smoke` 完成 21/21 |
| 性质 | **装置缺陷**，不是产品红/绿；登记 `D-T2`（器械缺陷） |

**防线**：smoke 脚本随 case 目录打包；smoke 失败必须显式 `BLOCKED`，不得静默跳过；smoke 与正式样本分开计数（22 行含 smoke，headline 21）。

## 5. guard 面误用风险（口径事故）

| 项 | 事实 |
|---|---|
| 现象 | probe judge 21/21 `UNDECIDABLE(guard_face_not_established)`；部分叙述曾以「21/21 PASS」指代 |
| 真相 | guard = `t_record is not None`；prokaryon truth DB 无 terminal_record 表 ⇒ guard 结构性不可用 |
| F40 PASS 语义 | 执行状态（case 跑完），**不是器械自检** |
| 合法自检面 | kernel / ui / clock / identity = 4/4 true（21/21） |

**防线**：report/HTML 一律写「21/21 F40 执行 PASS；guard 面 UNDECIDABLE」；器械自检只引 4 个合法面；不得把 guard 的 false 写成产品红/绿（见 `r13_5c/gaps/g5_g8_guard.md`）。

## 6. `public/schema/anchor/*` 窗口内改动（P0-2，已授权）

| 项 | 事实 |
|---|---|
| 现象 | R13.5b 窗口内 `public/schema/anchor/*` 7 文件被改动，归属待确认（疑模块13 WP01） |
| 状态 | 2026-11-14 人类**授权**该次改动（确认为窗口内合法改动；记录授权；不回退） |
| 风险 | `public/` 未入 git，缺基线难以自动对账 |

**防线**：`public/` 改动前后做目录 SHA256 快照并落证据；任何 `public/` 写必须走 s0401 + s0601（契约变更）；不得以「零引用」删除。

## 7. R13.5c 本轮墙值与资源

| 项 | 值 |
|---|---|
| 新 live case | **0**（本轮为既有直接插桩 raw 的再分析） |
| 片墙 | 不适用（无 live 片） |
| 资源门 | 侦察时 avail 14820 MB；阈值 6144 MB / 本进程 RSS <1 GB —— 未触发 |
| 共享面 | 4096 FREE、8770 FREE、23333 LISTEN（Cherry，未触碰）；未按名杀进程 |
| 结论 | **R13.5c 未新增超墙事故**；后续若跑 live，按 §1 规则执行 |

## 8. 事故 → 防线映射

| 事故 | 根因类别 | 防线落点 |
|---|---|---|
| 片墙 377–446 s | 整片无硬墙/无投影 | ≤3 case/片、whole=300 s、开跑前投影 |
| 编码 mojibake | D-T?（工具通道） | edit/Python UTF-8、快照+hash、CJK 校验 |
| O2 未重放 | 恢复基座缺代 | 控制流取证、口径标注、重放计划 |
| smoke 缺失 | D-T2 器械 | 脚本随包、BLOCKED 显式 |
| guard 误称 PASS | D-T1 口径 | 4 合法面 + guard UNDECIDABLE |
| public 窗口改动 | 基线缺失 | pre/post SHA、s0401/s0601、人类授权 |
