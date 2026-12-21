# f37-anchor-discovery · exp3 三方归一化实验计划（GL-CUI）

- 日期：2026-11-13
- 角色：GL-CUI（三方对比实验组中层 lead）
- 性质：本机归一化实验 + 中文决策报告；**不改架构方向、不裁决开放问题、不宣称产品闭合**
- 写面：`test_reports/f37/drift/anchor-discovery/exp3/**`、`.../report_cui/**`、本 spec 目录
- 禁写：`public/**`、`.eureka/**`、`.anchors/**`、`modules/**`（CUI 只读 import）、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`f37-drift-repair/**`、`f37-homura-s-gun/**`

---

## 1. 三方定义（归一化口径）

| 方 | 机制 | 首次基线 | 稳态发现 | 变更源 |
|---|---|---|---|---|
| 原系统 | 逐 scope 前缀 `os.walk` + 只收 `.md` + cap=64 + 逐文件全文解析（`modules/模块0/u0_hsg_signal.py`，真实函数） | O(候选数) | **每次全扫**（O(N)） | 无（只能重扫） |
| H-T-M-1 | A1 写路径自注册 + A4 有界基线 + ≤4KB 头探针 + SQLite/MMR/roaring | O(N) | O(Δ) | 写路径事件（harness 注入） |
| CUI-Panguan | DJCT：Delta Journal + CAS + Tree（分片 HAMT + 根哈希）+ checkpoint + 增量 apply | O(N) 事件灌入 | O(Δ)（ingest + checkpoint） | 写路径事件 / 非管理员 watcher |

**诚实边界**：
- CUI 本体不做目录扫描，也不做 claim 抽取；D1（发现哪些文件变了）来自事件源，D2（claim 抽取）由实验适配层补，报告中必须标注。
- 原系统只在注册 scope 前缀内、`.md`、深度 ≤6、cap=64 内工作；这是被测事实，不是实验缺陷。
- H-T-M-1 的 4KB 头探针有「头部在 4KB 之后」盲区；主语料不埋该盲区，另设红先证/限制说明。

## 2. 统一语料与变更

- N ∈ {100, 1000, 10000}；1e5/1e6 仅模型外推（标注）。
- 真实 `.md` 种子 130 份（`test_reports/f37/hsg/{new_standard,h14}/documents`）正文为主 + 变体标记。
- 布局：`scopes/a` 45% / `scopes/b` 20% / `misc`（非注册前缀）15% / `deep`（`scopes/a/l1..l7`，超出深度 6）10% / `runtime`（`.txt` 但含 header）10%。
- 50% 文档带 `anchor-header`，claim id 唯一；5 份 F701 型外部文档置于 `misc/`。
- 变更 K ∈ {1,10,100}：modify 50% / add 30% / delete 20%（K=1 为 modify）；确定性 seed；每次变更更新期望锚点映射。
- 每次稳态重复都从基线语料副本重建，避免状态污染；三方同 corpus/同变更清单。

## 3. 指标（统一定义）

1. `baseline_s_median`：首次索引/基线（同一语料 3 次独立实例；第 1 次记冷、第 2–3 次记预热后；主表取 3 次中位，冷/热分列在 summary）。
2. `steady_s_median`：变更完成后到「变更可见」的处理时间（3 次中位数；不含写文件本身）。
3. `processed_files`：稳态窗口实际处理文件数（原系统 = 枚举数；H-T-M-1/CUI = Δ）。
4. `query_anchor_s_median/p95`：锚点 id → 路径查询；原系统冷查 = 重扫，CUI = D2 附加索引（标注）。
5. `query_path_s_median`：路径查询（CUI = `tree.get`）。
6. `*_rss_peak_mb`：20ms 采样本进程 RSS 峰值。
7. `*_storage_bytes`：索引/存储目录字节数（内存后端 = 0，标注并给 RSS）。
8. 正确性：期望锚点映射 vs 实得（recall / precision / missing / extra / path mismatch）。
9. 依赖/权限/部署、跨平台：定性矩阵 + 实测证据（USN WinError 5 / RDCW 非管理员可用）。
10. 四值：`PASS / FAIL / BLOCKED / UNDECIDABLE`；`system_verdict = MEETS / MISSES` 与实验有效性分离。

## 4. 红先证 / 器械自检

- 通用：`anchor_map == expected` 必须能红（删一个期望项后断言必失败）；`expected` 非空（器械自检）。
- 原系统：cap/scope/suffix/depth 致漏必须能红（断言「全命中」必失败；断言「有漏」通过）。
- H-T-M-1：Δ=1 时 `processed == N` 必红；漏一个 Δ 后 `recall==1` 必红。
- CUI：`root_before != root_after`（断言相等必红）；漏一个 Δ 后 `missing==0` 必红。
- 每案先红后绿，记录 `red_ok/green_ok/non_tautological`。

## 5. 执行与时间墙

- 统一经 F40 唯一入口：`test_reports/_harness/test_entry_adapter.py`。
- 单 case ≤120s；整轮 ≤300s；stall 30s；不弹窗；不跑 dev/live；不联网；不 pip。
- 所有临时语料/索引落 `exp3/tmp/**`，finally 清理。
- CUI 持久化适配器（sqlite/fs）逐对象同步落盘，1e3 基线 20s/115s → 仅小规模实测，1e4 标 `BLOCKED(cost)` + 外推；这是重要工程结论。

## 6. 拓扑与委派

共享基线（GL 冻结）：`exp3/_harness/{common3.py,corpus3.py,runner3.py}`；adapter 协议见 runner3 docstring。叶**不得改**共享基线；有 bug 上报 GL。

| 节点 | 角色 | 交付 | 依赖 |
|---|---|---|---|
| E1 | 叶 | `adapters/original.py` + `e1_original/result_*.json` + `findings.md` | 共享基线 |
| E2 | 叶 | `adapters/htm1.py` + `e2_htm1/result_*.json` + `findings.md` | 共享基线 |
| E3 | 叶 | `adapters/cui.py`、`adapters/cui_sqlite.py` + `e3_cui/**` + `findings.md` | 共享基线 |
| E4 | 叶 | 非管理员 watcher + USN 复核 + `e4_source/**` | 共享基线 |
| E5 | 叶 | `report_cui/index.html` + `charts/*.png` + `make_charts.py` | E1–E4 |
| V | 独立核验叶 | `e5_verify/VERIFY3.md` + 独立复跑证据 | E1–E4 |

## 7. 证据与台账

- 原始结果：`exp3/eN_*/result_*.json`（含 samples/selfcheck/red_first）。
- F40 证据：`exp3/eN_*/runs/**`（result/time_wall/preflight/resources/orphans）。
- 报告：`test_reports/f37/drift/anchor-discovery/report_cui/index.html`。
- task_id 台账在本文件 §8 与 `report_cui/index.html` 附录；逐字回填。

## 8. task_id 台账（逐字）

| 阶段 | subagent_type | task_id | 状态 |
|---|---|---|---|
| E1 原系统（含 E1b uncapped / v2 复核） | general | `ses_e2f4bb20affeqLM3IEHpITwhnl` | 已完成 |
| E2 H-T-M-1（v2 fixture 修复后重跑） | general | `ses_e2f4b87d9ffenT0zYw1m4ImDbw` | 已完成 |
| E3 CUI-Panguan（v2 重跑） | general | `ses_e2f3f06a1ffegPubwCWIFihkFK` | 已完成 |
| E4 变更源解锁 | general | `ses_e2f1ba6d8ffemcpL6qpZKEolPg` | 已完成 |
| E5 报告/图表 | general | `ses_e2eebb9dbffeRMV4t0OBBoz0vR` | 已完成 |
| V 独立核验 | general | `ses_e2f047c6affe0T0CF4oGRPNxMr` | 已完成 |
