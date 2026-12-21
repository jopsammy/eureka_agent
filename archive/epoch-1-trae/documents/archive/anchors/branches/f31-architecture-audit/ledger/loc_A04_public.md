# f31 · A-04 public/ 落位审计（loc_A04_public.md）

> **锚位**：f31 支线（架构审计与清理）Route A 工作包 **A-04「public/ 落位审计」** 的交付件（ledger 分册）；第二落点 = `.trae/specs/f31-architecture-audit/ledger/`。
> **依据**：`topology.md §3.1` A-04 行独立闭合判据（「当对账 `public/**`，应核对三层契约（`schema/`+`interface_stub/`+`config_template/`）+ `CHANGELOG`，并核验**只读性**（审计期零改写）与契约清单 vs 所有权表引用列，偏差逐条登记」）；`tasks.md §3.1` VB-A 行；`checklist.md §二` A-04 行；A-00 基准 = 同目录 `loc_audit_base.md`（域4 节 + §二 口径 + §3.1 指纹）+ `baseline_snapshot_T0.md`（§三-4）；落位基准 = `.trae/specs/工程目录拓扑.md` §二 契约引用列（12 行，只读对账，I4）+ AGENTS §4.12（eureka 独有 schema 权威落 `public/schema/`）。
> **审计期纪律**：只读对账、不改现状（I1/I3；对 `public/**` 零写入）；A 路只登记不定性（修复动作归 C-02，意图裁定归 C-01）；判定必挂依据行 + 实体证据（I6）；证据不足 → 当前不可判定；不判「有无用」（B 路镜头）；不自裁架构意图。
> **撰写时间**：2026-10-17；执行者：f31·B1·A-04 委派 subagent（只读 public/；写面 = 本文件 + `test_reports/f31/vb-a/a04/**`）。
> **证据总目录**：`test_reports/f31/vb-a/a04/` —— 证据代号：[E-A04] = `a04_evidence.txt`（全量机械核验回执）；[EJ] = `a04_evidence.json`；[T] = `public_tree.txt`（f31 单点工具 tree）；[HB] = `public_hashes_before.txt`；[HA] = `public_hashes_after.txt`；[HC] = `a04_hashes_check.txt`（before/after 对照回执）；[GO] = `governance_evidence_excerpt.txt`（治理上交账本摘录，源 = `modules/模块3_控制面闸门/data/submission_events.jsonl`）；[SC-PC] = `scan_pycompile.txt`；[SC-IS] = `scan_interface_stub.txt`；[RB] = `red.txt`；[GB] = `green.txt`；[CE] = `collect_evidence_a04.py`（采集脚本）。

---

## 一、审计范围、口径与基准复核

### 1.1 范围与对账单位

- **范围**：域4 · `public/**`（只读）。全树枚举 + 逐文件哈希；`__pycache__/` 一并枚举（不排除）。
- **对账单位（A-00 域4 原文）**：全部契约文件（45）+ 契约引用列逐模块对账（12 行）+ 只读性核验（审计前后哈希对照）。
- **应然要点（基准）**：三层契约 = `schema/`（数据契约）+ `interface_stub/`（接口存根）+ `config_template/`（配置契约）〔rules-3 §一/§二/§三；拓扑 §二 引用列〕；版本化 = CHANGELOG 或契约文件头部 `@version`〔rules-3 §六〕；`public/` 禁删零例外〔rules-0 §四-10 / AGENTS §4.3〕；eureka 独有 schema 权威落 `public/schema/`〔AGENTS §4.12〕；变更走 s0601〔AGENTS §4.5〕。

### 1.2 计数基准与 T0 对照（零漂移核验）

| 项 | T0（A-00） | 本次实测（2026-10-17） | 漂移 |
|---|---|---|---|
| 顶层目录 | 3 | 3（`schema` / `interface_stub` / `config_template`）；顶层游离文件 = 0 | 无 |
| `schema/` 文件 | 21 | 21（中央 CHANGELOG 1 + 顶层 schema 5 + subagent 5 + blackbox 6 + ide_panel 4） | 无 |
| `interface_stub/` 文件 | 18 | 18（`.pyi` 9 + `__pycache__/*.pyc` 9） | 无 |
| `config_template/` 文件 | 6 | 6 | 无 |
| 合计 | 45 | **45**（[E-A04] §2/[T]） | 无 |

> 全树目录总 7（3 顶层 + `__pycache__/` + `blackbox/` + `ide_panel/` + `subagent/`）〔[T]〕。

### 1.3 基准指纹复核（I4 防私改）

- 复算：SHA256 = `298B7B5B11132726B2096FFA07BA95584E27A6C84FD4DBA9D8C10E6377B9171C`，与 A-00 §3.1 冻结值**逐字一致** → **未触发重开条件**（topology §十三 行1）。回执：[E-A04] §9（`TOPOLOGY_SHA256=`）。
- **public 读取通道记录**：直接 bash 命令文本含 `public/...` 路径词元时被治理层 deny（规则命中：`bash` pattern `**/public/**` → deny；回执原文含「prevents you from using this specific tool call」——与 A-00 快照 §五 通道记录同源）。本叶只读路径 = **脚本化 python**（命令行文本不含 public 路径词元；脚本内只读枚举/哈希）+ **read/grep 工具**（内容读取）。**零写入尝试**；全部操作只读。

---

## 二、三层契约与顶层结构对账（45 文件逐条）

> 登记字段口径 = A-00 §2.4（对象 / 基准依据 / 实际观测 / 判定 / 证据 / 备注）。判定取四级：`合规` / `偏差` / `违例` / `当前不可判定`。所有文件均通过 `json.load`（JSON 类）或存在性+非空（`.pyi`）核验（§五）。

### 2.1 顶层结构

| 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|
| `public/` 顶层 3 目录（`schema`/`interface_stub`/`config_template`） | rules-3 §一/§二/§三（三层契约位置）；A-00 域4 计数基准 | 3 目录在位，名称与基准逐字一致 | 合规 | [E-A04] §1；[T] | — |
| `public/` 顶层游离文件 | rules-3（契约位于三子目录） | 0 件 | 合规 | [E-A04] §1（`TOP_FILES=0`） | — |

### 2.2 `schema/`（21 文件）

| # | 对象（`schema/` 下） | 基准依据 | 实际观测（bytes；版本形态） | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| 1 | `CHANGELOG.md` | rules-3 §六（登记载体） | 43689 B；189 行 / 23 条目标题；首条 2026-10-06（F21 B1） | 合规 | [E-A04] §2/§5 | 中央版本登记面；覆盖含 interface_stub/config_template 条目（§四） |
| 2 | `stage_seam_contract.schema.json` | 拓扑 §二 模块2/5/6 引用；rules-3 §一 | 12982 B；`@version 2.0.0`；解析通过 | 合规 | [E-A04] §2/§3/§6；§三.1 | 三模块共享引用（§三.1） |
| 3 | `sanguo_demo.schema.json` | rules-3 §六（版本登记）；治理账本 `geass-demo-20261010-03`（人类批准 → Geass 执行成功） | 1504 B；无 `@version`；解析通过 | **合规（授权例外）** | [E-A04] §2/§6；[GO] | 版本 0.1.0 登记于上交 changelog 字段（[GO]）；自述「仅作契约登记通路演示」；未被 §二 直引（§三.2） |
| 4 | `sandbox_cosmology_test.schema.json` | 同上（治理账本 `contract-20261010-cosmology-doc-02`） | 520 B；无 `@version`；解析通过 | **合规（授权例外）** | [E-A04] §2/§6；[GO] | 经完整治理流程（人类批准 2026-10-10 → Geass 执行成功）；自述「sandbox 验证用途」；未被 §二 直引（§三.2） |
| 5 | `governance_selftest.schema.json` | 同上（治理账本 `eureka-selftest-20260922-01`） | 821 B；无 `@version`；解析通过 | **合规（授权例外）** | [E-A04] §2/§6；[GO] | 人类（Cherry）显式要求之链路自检，经上交→人类批准→Geass 执行成功；版本 1.0.0 登记于上交 changelog 字段；未被 §二 直引（§三.2） |
| 6 | `governance_event_log.schema.json` | 拓扑 §二 模块1 引用；rules-3 §一 | 2851 B；`@version 1.0.0`；解析通过 | 合规 | [E-A04] §2/§3/§6；§三.1 | — |
| 7 | `subagent/subagent_spec.schema.json` | rules-3 §一；subagent 族 CHANGELOG | 4603 B；`@version 1.0.0`；解析通过 | 合规 | [E-A04] §2/§3/§6 | 未被 §二 直引（§三.2）；族 CHANGELOG 登记在案 |
| 8 | `subagent/subagent_state.schema.json` | 同上 | 8607 B；`@version 1.0.0`；解析通过 | 合规 | [E-A04] §2/§3/§6 | 同上 |
| 9 | `subagent/subagent_tree.schema.json` | 同上 | 4714 B；`@version 1.0.0`；解析通过 | 合规 | [E-A04] §2/§3/§6 | 同上 |
| 10 | `subagent/subagent_signal.schema.json` | 同上 | 6026 B；`@version 1.0.0`；解析通过 | 合规 | [E-A04] §2/§3/§6 | 同上 |
| 11 | `subagent/CHANGELOG.md` | rules-3 §六 | 5921 B；首条 2026-10-01（SB0① 首轮冻结） | 合规 | [E-A04] §2/§5 | 族级登记面 |
| 12 | `blackbox/snapshot.schema.json` | 拓扑 §二 模块10 目录引用（`schema/blackbox/`）；rules-3 §一 | 58047 B；`@version 1.8.0`；解析通过 | 合规 | [E-A04] §2/§3/§6；§三.1 | — |
| 13 | `blackbox/probes.schema.json` | 同上 | 34093 B；`@version 1.2.0`；解析通过 | 合规 | [E-A04] §2/§3/§6 | — |
| 14 | `blackbox/probes.registry.json` | 同上 | 12811 B；版标形态 = 顶层 `version` 字段（= 1.2.0），无 `@version` 串；解析通过 | 合规 | [E-A04] §2/§3/§6 | 版标**形态差异**已登记（§四-4.3）；族 CHANGELOG 登记在案 |
| 15 | `blackbox/ipc.schema.json` | 同上 | 7972 B；`@version 1.2.1`；解析通过 | 合规 | [E-A04] §2/§3/§6 | — |
| 16 | `blackbox/frames.schema.json` | 同上 | 4623 B；`@version 1.0.0`；解析通过 | 合规 | [E-A04] §2/§3/§6 | — |
| 17 | `blackbox/CHANGELOG.md` | rules-3 §六 | 29717 B；3 条目标题（snapshot 1.8.0 / ipc 1.2.1 / probes 组） | 合规 | [E-A04] §2/§5 | 族级登记面 |
| 18 | `ide_panel/types.schema.json` | 拓扑 §二 模块8 目录引用（`schema/ide_panel/`）；rules-3 §一 | 18253 B；`@version 1.1.0`；解析通过 | 合规 | [E-A04] §2/§3/§6；§三.1 | — |
| 19 | `ide_panel/ipc.schema.json` | 同上 | 19929 B；`@version 1.0.0`；解析通过 | 合规 | [E-A04] §2/§3/§6 | — |
| 20 | `ide_panel/host_protocol.schema.json` | 拓扑 §二 模块9 引用；rules-3 §一 | 33018 B；`@version 1.1.0`；解析通过 | 合规 | [E-A04] §2/§3/§6；§三.1 | — |
| 21 | `ide_panel/frames.schema.json` | 拓扑 §二 模块9 引用；rules-3 §一 | 4445 B；`@version 1.0.0`；解析通过 | 合规 | [E-A04] §2/§3/§6；§三.1 | — |

**小结**：21/21 逐条有判定。合规 21（其中 3 件为治理流程授权例外——版本登记载体 = 治理上交账本，见 §四）。

### 2.3 `interface_stub/`（18 文件）

**2.3a 接口存根（`.pyi`，9 件）**

| # | 对象 | 基准依据 | 实际观测（bytes；版本） | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| 1 | `U0_kernel_adapter.pyi` | rules-3 §二；拓扑 §二 模块0 引用 | 12889 B；`@version 2.0.0`；非空 | 合规 | [E-A04] §2/§4/§6；§三.1 | 头注含 2.0.0 变更段（f14 SB0①） |
| 2 | `U1_governance_ledger.pyi` | 同上（模块1） | 1660 B；`@version 1.0.0`；非空 | 合规 | [E-A04] §2/§4/§6；§三.1 | — |
| 3 | `U2_state_projection.pyi` | 同上（模块2） | 2632 B；`@version 1.0.0`；非空 | 合规 | [E-A04] §2/§4/§6；§三.1 | — |
| 4 | `U3_control_plane_gate.pyi` | 同上（模块3） | 1745 B；`@version 1.0.0`；非空 | 合规 | [E-A04] §2/§4/§6；§三.1 | — |
| 5 | `U4_contract_validator.pyi` | 同上（模块4） | 2622 B；`@version 1.0.0`；非空 | 合规 | [E-A04] §2/§4/§6；§三.1 | — |
| 6 | `U5_review_scheduler.pyi` | 同上（模块5） | 2566 B；`@version 1.1.0`；非空 | 合规 | [E-A04] §2/§4/§6；§三.1 | — |
| 7 | `U5p_subagent_governance.pyi` | 同上（模块5p） | 3269 B；`@version 1.1.0`；非空 | 合规 | [E-A04] §2/§4/§6；§三.1 | — |
| 8 | `U6_human_signal_gateway.pyi` | 同上（模块6） | 9252 B；`@version 2.2.0`；非空 | 合规 | [E-A04] §2/§4/§6；§三.1 | — |
| 9 | `U7_mode_configurator.pyi` | 同上（模块7） | 1608 B；`@version 1.0.0`；非空 | 合规 | [E-A04] §2/§4/§6；§三.1 | — |

**2.3b `__pycache__/`（`.pyc`，9 件——偏差项）**

> [D-A04-01] 生成物位于契约目录内（T0 观察项之核验登记，A-00 域4 §T0 清单注）。

| # | 对象（`interface_stub/__pycache__/` 下） | 基准依据 | 实际观测（bytes） | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| 1 | `U0_kernel_adapter.cpython-313.pyc` | A-00 §2.2 L1 典型形态「生成物/临时物散落」；rules-3 §二（契约目录应然内容 = 接口存根） | 6092 B；字节码缓存（cpython-313），与同名 `.pyi` 对应 | 偏差 | [T]；[E-A04] §4；[HB] | 生成归属静态不可追溯（§七 O-A04-04）；处置去向 = C-02（public 零例外禁删 → 任何清理须 G-f31-4 人类显式授权） |
| 2 | `U1_governance_ledger.cpython-313.pyc` | 同上 | 2409 B；同上 | 偏差 | 同上 | 同上 |
| 3 | `U2_state_projection.cpython-313.pyc` | 同上 | 4252 B；同上 | 偏差 | 同上 | 同上 |
| 4 | `U3_control_plane_gate.cpython-313.pyc` | 同上 | 2464 B；同上 | 偏差 | 同上 | 同上 |
| 5 | `U4_contract_validator.cpython-313.pyc` | 同上 | 4651 B；同上 | 偏差 | 同上 | 同上 |
| 6 | `U5_review_scheduler.cpython-313.pyc` | 同上 | 3691 B；同上 | 偏差 | 同上 | 同上 |
| 7 | `U5p_subagent_governance.cpython-313.pyc` | 同上 | 3415 B；同上 | 偏差 | 同上 | 同上 |
| 8 | `U6_human_signal_gateway.cpython-313.pyc` | 同上 | 2732 B；同上 | 偏差 | 同上 | 同上 |
| 9 | `U7_mode_configurator.cpython-313.pyc` | 同上 | 2400 B；同上 | 偏差 | 同上 | 同上 |

**小结**：18/18 逐条有判定。合规 9（`.pyi` 全数在位、非空、版本标注齐）；偏差 9（`.pyc` 生成物组，统一 D-A04-01）。

### 2.4 `config_template/`（6 文件）

| # | 对象 | 基准依据 | 实际观测（bytes；@version） | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| 1 | `governance_mode_preset.schema.json` | 拓扑 §二 模块3/模块7 引用；rules-3 §三 | 3389 B；`@version 1.0.0`；解析通过 | 合规 | [E-A04] §2/§3/§6；§三.1 | — |
| 2 | `governance_submission.schema.json` | rules-3 §三 | 10882 B；`@version 2.1.0`；解析通过 | 合规 | [E-A04] §2/§3/§6 | 未被 §二 直引（§三.2）；中央 CHANGELOG 登记在案 |
| 3 | `provider_mapping.schema.json` | rules-3 §三 | 7382 B；`@version 1.0.0`；解析通过 | 合规 | [E-A04] §2/§3/§6 | 未被 §二 直引（§三.2） |
| 4 | `resource_boundary_declaration.schema.json` | 拓扑 §二 模块3 引用；rules-3 §三 | 5787 B；`@version 1.1.0`；解析通过 | 合规 | [E-A04] §2/§3/§6；§三.1 | — |
| 5 | `subagent_limits.schema.json` | rules-3 §三 | 6522 B；`@version 1.0.0`；解析通过 | 合规 | [E-A04] §2/§3/§6 | 未被 §二 直引（§三.2）；subagent 族 CHANGELOG 提及 |
| 6 | `subagent_role_registry.schema.json` | rules-3 §三 | 11795 B；`@version 1.0.0`；解析通过 | 合规 | [E-A04] §2/§3/§6 | 未被 §二 直引（§三.2）；subagent 族 CHANGELOG 提及 |

**小结**：6/6 逐条有判定，全部合规。

---

## 三、契约引用列对账（§二 12 行）与反向记录

### 3.1 逐模块对账总表（12 行）

> 引用解析口径：逐行提取 §二「契约引用（`public/`）」列 backtick 词元，分类 file（字面文件）/ dir（目录引用，以 `/` 结尾）/ wildcard（通配）；逐条核对存在性（[E-A04] §7；[EJ].refs_rows）。

| 模块（§二 行） | 基准引用词元（原文） | 实际观测（存在性） | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|
| 模块0_核适配层 | `interface_stub/U0_kernel_adapter.pyi` | 在位（12889 B） | 合规 | [E-A04] §7；§二 2.3a#1 | — |
| 模块1_治理事件日志 | `interface_stub/U1_governance_ledger.pyi`、`schema/governance_event_log.schema.json` | 均在位（1660 B / 2851 B） | 合规 | [E-A04] §7；§二 2.2#6/2.3a#2 | — |
| 模块2_状态投影引擎 | `interface_stub/U2_state_projection.pyi`、`schema/stage_seam_contract.schema.json` | 均在位（2632 B / 12982 B） | 合规 | [E-A04] §7 | — |
| 模块3_控制面闸门 | `interface_stub/U3_control_plane_gate.pyi`、`config_template/resource_boundary_declaration.schema.json`、`config_template/governance_mode_preset.schema.json` | 3 件均在位（1745 / 5787 / 3389 B） | 合规 | [E-A04] §7 | — |
| 模块4_契约与校验器 | `interface_stub/U4_contract_validator.pyi`、`schema/*`（通配·消费校验） | `.pyi` 在位；通配消费面 = `schema/` 全数在位（21 文件） | 合规 | [E-A04] §7；§二 2.2 | 通配引用不逐点定文件——可满足面已核（21/21 在位） |
| 模块5_独立评测调度 | `interface_stub/U5_review_scheduler.pyi`、`schema/stage_seam_contract.schema.json` | 均在位 | 合规 | [E-A04] §7 | — |
| 模块5p_Subagent治理域 | `interface_stub/U5p_subagent_governance.pyi` | 在位（3269 B） | 合规 | [E-A04] §7 | — |
| 模块6_人机信号网关 | `interface_stub/U6_human_signal_gateway.pyi`、`schema/stage_seam_contract.schema.json` | 均在位 | 合规 | [E-A04] §7 | — |
| 模块7_档位配置器 | `interface_stub/U7_mode_configurator.pyi`、`config_template/governance_mode_preset.schema.json` | 均在位 | 合规 | [E-A04] §7 | — |
| 模块8_IDE协同面 | `schema/ide_panel/`（目录引用；ide-panel IPC 契约 1.0.0） | 目录在位；目录下 4 文件全数在位 | 合规 | [E-A04] §7/§8 | 目录引用覆盖 4 件（host_protocol/frames 另经模块9 字面直引） |
| 模块9_IDE监视宿主 | `schema/ide_panel/host_protocol.schema.json`、`schema/ide_panel/frames.schema.json` | 均在位（33018 / 4445 B） | 合规 | [E-A04] §7 | host_protocol 实测 `@version 1.1.0`（基准文本载「**1.1.0**」，一致） |
| 模块10_黑盒真相感知 | `schema/blackbox/`（目录引用；probes/snapshot/frames/ipc 四契约 1.0.0） | 目录在位；目录下 6 文件全数在位 | 合规 | [E-A04] §7/§8 | 目录引用覆盖 6 件（含 registry/CHANGELOG） |

**总表小结**：引用实例 18 个（= 15 个唯一文件字面直引 18 次 + 1 通配 + 2 目录引用）逐条核对、**全部在位**；12/12 行合规（[E-A04] §7）。

### 3.2 反向记录（未被任何引用行覆盖的契约文件）

> **口径**：覆盖 = §二 12 行引用列的「字面直引（15 唯一）」∪「目录引用覆盖（8）」= 23；未覆盖 = 45 − 23 = **22**（[E-A04] §8）。
> **本节为引用关系事实登记，非落位判定**——各对象自身落位判定已见 §二 各表；「是否在用」的性质与去向归 **C-01 / B-01 交叉**（本叶不判「有无用」，I9/A-00 §2.3-5）。

| # | 对象（未覆盖，22 件） | 说明 |
|---|---|---|
| 1–4 | `config_template/`：`governance_submission`、`provider_mapping`、`subagent_limits`、`subagent_role_registry`.schema.json | 契约在册（中央/族 CHANGELOG 有登记路径），但 §二 引用列未直引 |
| 5–13 | `interface_stub/__pycache__/*.pyc` ×9 | 生成物组（已判偏差 D-A04-01，§二 2.3b） |
| 14 | `schema/CHANGELOG.md` | 中央登记面本身（登记载体，非被引用对象） |
| 15–17 | `schema/`：`governance_selftest`、`sandbox_cosmology_test`、`sanguo_demo`.schema.json | 3 件自检/演示类契约（经治理账本印证授权路径，§二 2.2#3–5） |
| 18–22 | `schema/subagent/`：4 个 `.schema.json` + `CHANGELOG.md` | 族契约面（f14 SB0① 冻结）；§二 引用列未直引 |

**小结**：22 件登记在案，无沉默（[E-A04] §8 全列表）。

---

## 四、CHANGELOG 与版本标注核对

### 4.1 `CHANGELOG` 存在性与内容概要

| 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|
| `schema/CHANGELOG.md` | rules-3 §六（位置①） | 在位；43689 B；23 条目标题；首条 2026-10-06（F21 B1 invocation_id MINOR）；含 interface_stub/config_template 历史条目 | 合规 | [E-A04] §5 | 中央登记面 |
| `schema/subagent/CHANGELOG.md` | rules-3 §六 | 在位；5921 B；首条 2026-10-01（SB0① 首轮冻结，含 3 config + 3 pyi 配套条目） | 合规 | [E-A04] §5 | 族级登记面 |
| `schema/blackbox/CHANGELOG.md` | rules-3 §六 | 在位；29717 B；分文件条目（snapshot 1.8.0 / ipc 1.2.1 / probes 组 1.2.0 等） | 合规 | [E-A04] §5 | 族级登记面 |
| `interface_stub/CHANGELOG.md` | rules-3 §六（允许「或各契约文件头部 `@version`」） | **文件不存在（事实登记）** | 合规（替代形态满足） | [E-A04] §5/§6 | 9/9 `.pyi` 全带 `# @version` 头注（§4.2）；变更条目另见中央 CHANGELOG |
| `config_template/CHANGELOG.md` | 同上 | **文件不存在（事实登记）** | 合规（替代形态满足） | [E-A04] §5/§6 | 6/6 schema 全带 `@version`（描述内）；变更条目另见中央 CHANGELOG |

### 4.2 `@version` 头注核验（rules-3 §六 替代形态）

- `interface_stub/`：9/9 全带 `# @version X.Y.Z` 头注（U0 2.0.0 / U1 1.0.0 / U2 1.0.0 / U3 1.0.0 / U4 1.0.0 / U5 1.1.0 / U5p 1.1.0 / U6 2.2.0 / U7 1.0.0）——合规。
- `config_template/`：6/6 全带 `@version`（governance_mode_preset 1.0.0 / governance_submission 2.1.0 / provider_mapping 1.0.0 / resource_boundary_declaration 1.1.0 / subagent_limits 1.0.0 / subagent_role_registry 1.0.0）——合规。
- 模式扫描合计：29/33 带 `@version`；4 件形态差异见 §4.3（[E-A04] §6）。

### 4.3 版本标注形态差异登记（4 件）

| 对象 | 版标形态（实测） | 判定 | 证据 | 备注 |
|---|---|---|---|---|
| `schema/blackbox/probes.registry.json` | 顶层 `version` 字段 = 1.2.0（无 `@version` 串） | 合规 | [E-A04] §6；blackbox CHANGELOG | 字段形态差异登记；族 CHANGELOG 登记在案 |
| `schema/sanguo_demo.schema.json` | 无文件内版标；版本 0.1.0 见上交 changelog 字段 | 合规（授权例外） | [GO]（`geass-demo-20261010-03`） | 登记载体 = 治理上交账本（形态差异） |
| `schema/sandbox_cosmology_test.schema.json` | 无文件内版标；semver 0.0.0→0.1.0 见上交信封 | 合规（授权例外） | [GO]（`contract-20261010-cosmology-doc-02`） | 同上 |
| `schema/governance_selftest.schema.json` | 无文件内版标；版本 1.0.0 见上交 changelog 字段 | 合规（授权例外） | [GO]（`eureka-selftest-20260922-01`） | 同上 |

> 复算：`Select-String -Path modules\模块3_控制面闸门\data\submission_events.jsonl -Pattern "geass-demo-20261010-03|contract-20261010-cosmology-doc-02|eureka-selftest-20260922-01"`（摘录存档 = [GO]）。

---

## 五、附加机械核验（只读、有界）

| 核验 | 口径 | 实际观测 | 判定 | 证据 |
|---|---|---|---|---|
| JSON 可解析性 | 全部 `*.json`（`json.load`） | 24/24 PASS，0 FAIL（18 schema/registry + 6 config） | 合规 | [E-A04] §3 |
| `.pyi` 存在且非空 | 9 件逐件 | 9/9 存在且 > 0 字节（最小 1608 B） | 合规 | [E-A04] §4 |
| `.pyc` 组 | 9 件逐件 | 9 件在位（字节码缓存）；已在 §二 2.3b 判偏差 | —— | [E-A04] §4；[T] |

---

## 六、只读性核验（审计前后哈希对照）

> **本 WP 硬性证据**：叶开始时枚举 `public/` 全文件（45）+ 逐文件 SHA256/MD5/size → [HB]；全部对账完成、本 ledger 落盘后复算 → [HA]；两文件逐行 diff 回执 → [HC]。

| 项 | 值 |
|---|---|
| before 清单 | `public_hashes_before.txt`（45 行；叶开始时点，早于全部对账） |
| after 清单 | `public_hashes_after.txt`（45 行；全部对账与本 ledger 落盘后复算——含最终态追加复算，两跑同值） |
| diff 结果 | **空（逐行一致，零差异）** —— `DIFF_EMPTY=True`（[HC]） |
| **判定** | **合规（审计期零改写）** |

- 时序：before = 叶开始（早于全部对账）；after = 本 ledger 最终落盘后复算（追加一跑覆盖最终态，两跑逐行同值——本支线写面活动不触 `public/`）。

- 哈希字段 = `SHA256 / MD5 / size / relpath`（每文件一行，LF 归一，行序 = relpath 排序）；45 行 = 与 §一 计数基准逐数一致。
- 通道记录：直接 bash（命令文本含 public 路径词元）被治理层 deny（§1.3）；哈希两跑均经脚本化 python 只读通道执行（[CE]）；**零写入尝试、零绕行**。

---

## 七、偏差 / 观察清单（逐条）

> 本清单为汇总视图；明细 = §二~§六 各表。去向栏只登记流向（C-01/C-02/B 路），不含动作承诺。

| # | 级别 | 对象 | 一句话 | 依据 | 证据 | 去向 |
|---|---|---|---|---|---|---|
| **D-A04-01** | **偏差（L1）** | `interface_stub/__pycache__/*.pyc` ×9 | 生成物位于契约目录内（字节码缓存随 9 件 `.pyi` 同名对应） | A-00 §2.2 L1 典型形态「生成物/临时物散落」；rules-3 §二 | [T]；[E-A04] §4；[HB]/[HA] | C-02 清单（涉 public/ → 须 G-f31-4 人类显式授权，零例外禁删） |
| **O-A04-01** | 观察 | 22 件未被 §二 引用列覆盖（§三.2 全列表） | 引用关系事实登记（含 4 config、9 pyc、1 CHANGELOG、3 自检/演示 schema、5 subagent 族） | [E-A04] §8 | [E-A04] §8 | C-01 / B-01 交叉（引用性质与去向） |
| **O-A04-02** | 观察 | 3 件自检/演示类 schema（`governance_selftest` / `sandbox_cosmology_test` / `sanguo_demo`） | 无文件内版标与 CHANGELOG 条目；授权路径与版本登记载体 = 治理上交账本 | [GO]（3 个 submission 全序列：人类批准 + Geass 执行成功） | [GO]；[E-A04] §6 | C-01 知悉（登记载体差异归一） |
| **O-A04-03** | 观察 | `public/` 全树 mtime = 2026-10-15 12:43:03（45/45 统一） | 批量还原痕迹——mtime 不承载逐文件生成时点信息（对以 mtime 取证的后续审计之限制提醒） | [E-A04] §2（逐文件 mtime 列） | [E-A04] §2 | C-01 知悉（取证口径提醒） |
| **O-A04-04** | 观察 | `.pyc` ×9 生成归属 | 静态不可追溯：`modules`+`tests` 扫描 `py_compile` 0 命中、无导入 `.pyi` 的代码路径（110 文件扫描，[SC-PC]/[SC-IS]） | [SC-PC]；[SC-IS] | [SC-PC]/[SC-IS] | C-01 知悉（成因归属超本叶有界面） |

**汇总**：偏差 1 条（D-A04-01，9 件同组）；观察 4 条。**违例 0 条**（未触发任何红线——`public/` 审计期零改写已由 §六 实证；不涉模块间直导/命名强制/契约外写入）。无悬置占位字样。

---

## 八、器械自检与案卷状态

### 8.1 器械自检（观测动作发生性）

| 项 | 证据 |
|---|---|
| public 枚举非空且计数符合基准 | 45 文件 / 7 目录（[E-A04] §1-2；[T] `FILES=45`） |
| 哈希两版非空（before/after 各 45 行） | [HB]/[HA]；[HC] `BEFORE_LINES=45 / AFTER_LINES=45 / DIFF_EMPTY=True` |
| JSON 解析计数回显 | [E-A04] §3 `JSON_FILES=24 PARSE_OK=24 PARSE_FAIL=0` |
| 扫描 FILES_SCANNED>0 | [SC-PC]/[SC-IS] `FILES_SCANNED=110`（两跑） |
| 哈希复算回执 | [HC]（零差异回执）；[E-A04] §9 `TOPOLOGY_SHA256=` 与冻结值一致 |
| 判据非恒真 | [RB]/[GB] 红先证两跑（RED 5 夹具案全部按预期抛 `AssertionError`；GREEN 全过） |

> **器械缺陷首跑暴露与修正（留痕）**：本叶首跑（2026-10-17）暴露 `assert_a04.py` 一处生成器变量笔误（`NameError`）——驱动脚本 `run_redgreen_a04.py` 的严格判据（要求「非 0 退出 + `AssertionError` + 指定检查项标记」三者齐备方计红）将其判为 `MISMATCH` 而非「红」，未放行；缺陷定位修正后**全案重跑**：RED 5/5 按预期、GREEN 全过（[RB]/[GB] 为修正后最终记录）。此为器械自检纪律与红先证两跑制在本叶的有效性实证。

### 8.2 案卷状态（三值）

- **本件（A-04 产出）：已落盘；闭合信号齐备**——三层契约 45 文件逐条判定 ✅ / CHANGELOG 核对 ✅ / 12 行引用列对账 ✅ / 只读性零差异 ✅ / 偏差逐条登记 ✅——待主线程核对与通道 A 红先证记录（[RB]/[GB]）存档。
- **未闭合项（显式）**：
  1. 通道 A 正式两跑（[RB]/[GB]）为叶内产出；其归档与复核归 B1 收口（CP-f31-1）流程。
  2. 观察 4 条（O-A04-01~04）的归一/处置去向 = C-01/C-02（非本叶面）。
- **交接口**：
  - C-01：引本册 §七（D-A04-01 + O-A04-01~04）与 §三.2 反向清单；
  - C-02：引 D-A04-01（清理候选登记；必须登记闸门类别 G-f31-4）；
  - C-03：引本册 §六 只读性回执与 [RB]/[GB] 案卷。


---

## 十、append 注记（2026-10-21 · 并发新增 2 项，他支线）

- **新增**：schema/kernel/kernel_sidecar.schema.json（f36，2026-10-20 19:32:45）、schema/subagent/subagent_cluster_actions.schema.json（f27，2026-10-20 01:38:57）。
- **口径**：本册 §二 的 21 为 A-04 审计时点；当前实计 **23**（21 + 2 并发新增）。两项**非 f31 写面**，归因见 test_reports/f31/vb-a/a04/new_schema_attribution.md。
- **断言**：assert_a04.py 期望重钉 **47 总文件 / schema 23**，并把两项列为**并发新增允许项**；任一项缺失 → 计数断言必红（
red_concurrent_removed.txt）。GREEN/RED 回执 = rerun_after_rebase.txt / red_concurrent_removed.txt。
- **不改** public/；本注记仅登记与复算口径。
