# f37-anchor-discovery · exp3 三方归一化实验结果登记

- 日期：2026-11-13
- 角色：GL-CUI（三方对比实验组中层 lead）
- 性质：本机归一化实验 + 决策报告；**未闭合、不裁决开放问题**
- 报告：`test_reports/f37/drift/anchor-discovery/report_cui/index.html`（中文）
- 图表：`report_cui/charts/01..08*.png`（Python matplotlib）
- 原始数据：`test_reports/f37/drift/anchor-discovery/exp3/summary_triad.json` + `exp3/eN_*/**`
- 独立核验：`exp3/e5_verify/VERIFY3.md`（PASS 30 / MISMATCH 4 / GAP 15；核验本身 PASS）

---

## 1. 四值结论

| 实验 | 值 | 说明 |
|---|---|---|
| 原系统（cap=64） | **PASS**（实验有效）+ `system_verdict=MISSES` | 1e4 只处理 128/6500≈2%，recall 1.48% |
| 原系统（uncapped） | **PASS**（1e2/1e3；1e4 仅 n=1） | 1e4 完整协议 `BLOCKED(cost)`；recall 65.0% |
| H-T-M-1 | **PASS + MEETS**（9/9） | Δ 与 N 解耦，recall 100%，索引约 1.8 MB |
| CUI-memory | **PASS + MEETS**（9/9） | O(Δ) 内核成立；1e4 基线 15–24 s，RSS 296–321 MB |
| CUI-sqlite | **PASS**（1e2 全量；1e3 基线探针） | 1e4 `BLOCKED(cost)`（外推基线≈260 s） |
| CUI-fs | **PASS**（1e2 基线探针） | ≥1e3 `BLOCKED(cost)`（≈151.6 ms/文件） |
| USN Journal | **BLOCKED(WinError 5)** | 非管理员卷句柄不可读（预期事实，非产品坏） |
| RDCW watcher | **PASS** | 非管理员可用；K=10/100 零漏检；CUI 端到端 unlock |

---

## 2. 关键数字（同会话 3 次中位；跨会话可差 ~2×）

| 系统 | N | baseline | steady Δ1 / Δ10 / Δ100 | processed | recall | storage |
|---|---|---|---|---|---|---|
| 原系统 cap=64 | 1e4 | 0.19–0.21 s | 0.18 s（恒定） | 128 | 1.48% | 0 |
| 原系统 uncapped | 1e4 | 9.25 s（n=1） | 8.68 s（n=1） | 6500 | 65.03% | 0 |
| H-T-M-1 | 1e4 | 3.06–3.99 s | 4.5 / 9.4 / 49.1 ms | 1/10/100 | 100% | 1.73–1.74 MB |
| CUI-memory | 1e4 | 15.0–24.3 s | 7.5 / 34.6 / 284.0 ms | 1/10/100 | 100% | 0（RSS 296–321 MB） |
| CUI-sqlite | 1e2 | 3.09–3.41 s | 52.7 / 354.2 / 1583.3 ms | 1/10/60 | 100% | 5.36–6.12 MB |
| CUI-sqlite | 1e3 | 26.03 s（探针） | — | — | — | 16.82 MB |

补充：
- CUI Δ1 恒写 **24 个树节点**（N=100/1e3/1e4 一致）；Δ10 164–199、Δ100 857–1408。
- CUI 1e4 基线因 `CUI-E-204`（1 MB 反向 Δ 帧）按 2000 文件/段分 5 次 checkpoint。
- H-T-M-1 的“roaring”实为 Python int 位图（非 RoaringBitmap），置位 O(N/64)。
- N=100 的 Δ=100 被 `corpus3.make_changes` clamp 到 60（表中标 `(clamp)`）。
- `enable_write_lock=False`（实验设置）。

---

## 3. 核心结论

1. **O(1)/O(Δ) 只在有变更信号时成立；首次基线永远是 O(N)。** H-T-M-1 1e4 基线 3–4 s；CUI-memory 15–24 s。
2. **原系统的“快”是有界盲区换来的。** cap=64×2=128，1e4 仅见 2%，recall 1.48%；解除 cap 后 8.7 s、recall 65%，剩余盲区为 scope/depth/suffix。
3. **CUI 的 O(Δ) 内核成立，短板在持久化适配器。** sqlite 1e3 基线 26 s、fs 151.6 ms/文件；1e4 sqlite `BLOCKED(cost)`。需批提交/分段 checkpoint/异步刷盘。
4. **H-T-M-1 是当前最轻默认。** 无 admin、stdlib、1e4 基线 3–4 s、Δ 5–50 ms、1.8 MB、recall 100%（以 D1 覆盖为前提）。
5. **E2 的 USN block 被非管理员 RDCW watcher 解锁（Windows）。** 事件亚毫秒级、K=10/100 零漏检；CUI 端到端 N=1e3 K=10：变更锚点 10/10 命中、总延迟 p50 34 ms；对照全量重扫 174 ms（5.72×）、全量重建 1389 ms（45.6×）。但 watcher 不持久，停机期事件仍需周期对账。

---

## 4. 推荐组合（证据支持，待人类裁决）

- **轻量默认 = H-T-M-1**（A1 写路径自注册 + A4 有界基线 + 4 KB 头探针 + SQLite/MMR/位图）。
- **发现源/回滚基座 = CUI-Panguan**（journal + CAS + 分片 HAMT + checkpoint）；**先做持久化批提交/分段 checkpoint**，否则只适合内存或 ≤1e3。
- **原系统退役为兜底**：仅无事件源冷启对账；必须 uncapped + 全后缀/全路径；默认 cap=64 不得用于闭合判定。
- **变更源**：非管理员 RDCW watcher 为主 + 周期对账；USN 仅提权回放；非 Windows 需 inotify/FSEvents 适配。

开放问题（选择题见报告 §9）：CUI 长期角色、1e5/1e6 目标、变更源策略、原系统 cap、D2 索引归属、非 Windows 优先级、4 KB 探针、对账频率。

---

## 5. 装置缺陷与留痕（必须保留）

- **D-T3 fixture 顺序缺陷**：runner 原为 `make_changes → build_baseline`，事件驱动系统变成幂等重放。已修为 `build_baseline（干净语料）→ make_changes → 计时 apply`；v1 结果改名 `*_v1_fixture_defect.json` 保留，不作为证据。
- **D-T2 器械假红**：sqlite 长 checkpoint 30 s 无心跳触发 STALL；加 5 s heartbeat 后 PASS；STALL 证据保留。
- **D-T4**：跨会话计时差 ~2×（VERIFY3 C1/C1b/C5/G9）；绝对毫秒只作同会话中位数。
- **D-T3**：1e4 `copytree` 快照 8–11 s 属装置成本，不计入系统稳态；1e4 拆单 Δ case。

---

## 6. 证据索引

| 对象 | 路径 |
|---|---|
| 中文决策报告 | `test_reports/f37/drift/anchor-discovery/report_cui/index.html` |
| 图表（8 张） | `report_cui/charts/01..08*.png` |
| 图表生成器 | `report_cui/make_charts.py` |
| 规范主表 | `exp3/summary_triad.json` |
| 原系统 | `exp3/e1_original/{findings.md,result_*.json,result_uncapped_*.json}` |
| H-T-M-1 | `exp3/e2_htm1/{findings.md,result_*.json}` |
| CUI-Panguan | `exp3/e3_cui/{findings.md,result_cui_*.json,probe_*.json,summary.json}` |
| 变更源 | `exp3/e4_source/{findings.md,rdcw_watcher.py,usn_recheck.json,result.json}` |
| 独立核验 | `exp3/e5_verify/VERIFY3.md` + `result.json` |
| 共享基线 | `exp3/_harness/{common3.py,corpus3.py,runner3.py}` |

---

## 7. task_id 台账（逐字）

| 阶段 | subagent_type | task_id |
|---|---|---|
| E1 原系统 | general | `ses_e2f4bb20affeqLM3IEHpITwhnl` |
| E2 H-T-M-1 | general | `ses_e2f4b87d9ffenT0zYw1m4ImDbw` |
| E3 CUI-Panguan | general | `ses_e2f3f06a1ffegPubwCWIFihkFK` |
| E4 变更源解锁 | general | `ses_e2f1ba6d8ffemcpL6qpZKEolPg` |
| E5 报告/图表 | general | `ses_e2eebb9dbffeRMV4t0OBBoz0vR` |
| V 独立核验 | general | `ses_e2f047c6affe0T0CF4oGRPNxMr` |

---

## 8. 实际写过的路径（自证）

- `test_reports/f37/drift/anchor-discovery/exp3/**`（含 `_harness/`、`adapters/`、`e1_original/`、`e2_htm1/`、`e3_cui/`、`e4_source/`、`e5_verify/`、`summary_triad.json`、`build_summary.py`、`_scratch/`）
- `test_reports/f37/drift/anchor-discovery/report_cui/**`
- `.trae/specs/f37-anchor-discovery/{exp3-plan.md,exp3-results.md}`

未写：`public/**`、`.eureka/**`、`.anchors/**`、`modules/**`（CUI 只读 import）、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`f37-drift-repair/**`、`f37-homura-s-gun/**`。
