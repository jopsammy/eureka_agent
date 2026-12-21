# GL-L0 组级台账（f37-anchor-discovery · 落地 L0 前置批）

> 角色：落地 L0 组级 lead（GL-L0，中层）。本批只做 L0：F-7/F-8 + WP-01 五类契约草案/测试/s0601 草案；**不写 `public/schema`**；不启动 WP-02..08。
> 日期：2026-11-13。来源：`task` 工具返回结果中的 `task_id`（由 GL-L0 逐字捕获；不采信子代理自述）。

## 1. 组级契约（冻结于派发前）

| 项 | 内容 |
|---|---|
| 组级产物 | F-7 可复算独立集 + F-8 六份点级 brief（同叶串行，写 `topology.md`）；五类契约草案 + 测试证据 + s0601 草案（并行独立叶） |
| 消费者 | GN-004（本批复核）、下一子波 Geass + s0601 + 人类门、WP-02..08 |
| 验收 | F-7 脚本可复跑且输出与文档逐字一致；F-8 六 WP 全覆盖；契约合法/非法双通过/双拒绝 + 双喂差异 0；F40 六值 PASS + 九件套 + orphans=[] |
| 基线 | `spec.md §13.2/§13.5`、`topology.md §3`、`tasks.md §2.1` |
| 失败回退 | F-7/F-8 回旧 §4 表 + 删除 `wp01/f7/**`；契约草案回 `wp01/contracts/**` 删除（`public/**` 未触碰）；均保留 partial 证据 |
| 共享窗口 | F40 唯一入口；`wp01/**` 写面按叶隔离（A: `f7/**`；B: `contracts/**`+`evidence/**`+`S0601_DRAFT.md`） |

## 2. 叶台账（actual_agent_id 逐字）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual_agent_id（task 工具返回） | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| GL-L0 | — | 上层拉起（group lead） | 组契约 / 整合 / 验收 / 台账 / 变更档 | （本节点 id 由上层捕获；不由本节点自填） | 本文件 + 变更档 | 进行中 |
| L0-A | `[P1]` | general | F-7 独立集形式化 + F-8 六份 brief | `ses_e2b039f25ffeu2It4f0P22YD6Q` | `topology.md §4` + `§10`；`wp01/f7/**` | **已交付**（待 GN-004 复核） |
| L0-B | `[P1]` | general | 五类契约草案 + 双喂测试 + CHANGELOG 草案 + s0601 草案 | `ses_e2b034f86ffe4u19j26UThdLJe` | `wp01/contracts/**` + `wp01/evidence/**` + `wp01/S0601_DRAFT.md` | **已交付**（待 GN-004 复核） |
| GN-004 | — | GN-004 | 五类 schema + 测试 + F-7/F-8 + s0601 草案独立审查 | `ses_e2af571b0ffer0fRD3gNNpYUt6` | 本文件 §4 + 变更档结果区 | **警示放行（CAUTION-PASS；HARD=0 / SOFT_BLOCK=0）** |

> L0-A 与 L0-B 并行派发（写面不相交）；F-7/F-8 在 L0-A 内**串行**（同写 `topology.md`）。

## 3. GL-L0 整合核验（非独立复核；独立复核归 GN-004）

| 项 | 结果 |
|---|---|
| 五类 schema sha256 | `change_record` = `d5a36750…19fc18`；`anchor_record` = `0cda4466…021633`；`injection_segment` = `1cbcf936…a45390`；`pending_candidate` = `b28e83c2…8c1031`；`shard_manifest` = `f381bdba…c58c65`（与 L0-B 自报逐字一致） |
| F-7 复跑 | `python test_reports/f37/drift/anchor-discovery/wp01/f7/wave_derive.py` → `RESULT = PASS`、`DERIVED_WAVES = 6`、`WIDTH_MAX = 2`、`OPTIMAL_MAKESPAN = 6`、`RED_FIRST = 7/7`、`EXIT=0`（与文档/自报一致） |
| F40 | `run_id=20261113T130602Z_12248`；`{PASS:1}`；exit 0；`wall_actual_total=0.534s`；`orphans=[]`；九件套齐全 |
| 契约测试 | 44 案 = 20 合法通过 + 24 非法拒绝；双喂 3 对 / 字段差异 0；Readiness 五值不同形；红先证 `RED_OK` |
| 写面自证 | 未触碰 `public/**`；`wp01/contracts/**` 与 `wp01/evidence/**` 均由 L0-B 写；`topology.md` 由 L0-A + GL-L0 同步 |

## 4. 残差与未闭合

| # | 项 | 状态 |
|---|---|---|
| R-1 | 五类契约仅为草案，未冻结、未落 `public/schema` | 未闭合（下一子波 Geass + s0601 + 人类） |
| R-2 | s0601 三项待人类选择题（落位路径 / 自拟枚举 / `content_oid` 可空） | 未裁决 |
| R-3 | F8-G1..G4 字段缺口（>4KB 可见性 / overflow 事件载体 / HTM1 行版本 / 桥对账水位） | 登记「回 WP-01 s0601」，未就地加字段 |
| R-4 | `topology.md §8.1` 第 2/4 项仍写「L1 宽度 3」，与 §4 形式化结果（6 波、宽度上限 2）不一致 | 超本叶写面（非 F-7/F-8 区段）→ 归 GL-PRE / PRE-T5 |
| R-5 | `tasks.md §3.2` task_id 台账未回填（本批硬边界禁写 `.trae/specs/**` 除 topology.md） | 由 GL-PRE / 上层 closeout 回填 |
| R-6 | GN-004 审查 | **已完成：`ses_e2af571b0ffer0fRD3gNNpYUt6`，CAUTION-PASS（无 HARD / 无 SOFT_BLOCK）** |
| R-7 | **GN-004 O-2（放行前置）**：`tasks.md` 的 `[P2]=WP-02∥WP-03∥WP-04` 与 4 波顺序仍与 F-7（`WP-03×WP-04` 同文件 + `04→03`）冲突 | 超本批写面 → 必须作为 `G-CONTRACT` 开启前置修正，归 GL-PRE / 主线程 |
| R-8 | **GN-004 O-1**：`tasks.md`/`note.md` 的 F-7/F-8 状态落后于 `topology.md` | 超本批写面 → 归 GL-PRE / 主线程同步 |
| R-9 | GN-004 观察项 O-3/O-5/O-6/O-8/O-11/O-12/O-13 | 已登记；O-7/O-10/O-4/O-9 已在本批内修正 |
