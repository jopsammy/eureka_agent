# f37-anchor-discovery · GL-GAP 组级契约（冻结 v1）

- 日期：2026-11-13
- 角色：GL-GAP（锚点发现缺口刺探组中层 lead）
- 性质：组级基线/口径冻结；各叶按契约为最小可验收单元交付；中层不自行宣称整体闭合
- 上游：`exp3-results.md`、`report_cui/index.html`、`decision.md`
- 下游：`.trae/specs/f37-anchor-discovery/**`、`report_gap/index.html`、人类裁决

> 本批**只做刺探实验 + 方案/呈裁**，不写产品代码，不落地 Homura's Gun。

## 0. 组级共享基线（所有叶只读引用）

| 基线 | 路径 | 口径 |
|---|---|---|
| 实验根 | `test_reports/f37/drift/anchor-discovery/gap/` | 只写此目录 |
| 共享工具 | `gap/_harness/gap_common.py` | Deadline / heartbeat / 四值 / 红先证 / RSS / 原子落盘 |
| 合成索引 | `gap/_harness/synth.py` | 预建合成行（不建真实文件）；memory/sqlite/sharded 三种后端 |
| 语料生成 | `exp3/_harness/corpus3.py` | **只读**；1e4 真实文件语料 |
| 结果格式 | 见 §3 | 每 WP 一个 `result.json` |
| 唯一测试入口 | `test_reports/_harness/test_entry_adapter.py` | 所有执行经此；禁止直跑 |

## 1. 角色与写面

- 中层（GL-GAP）：组级契约、调度、整合、残差、验收、呈裁；**不自闭合**。
- 叶：各自 WP 的最小可验收单元；写面仅 `gap/<wp>/**`（+ `gap/_harness/**` 只读）。
- 独立核验叶：只读所有实验产物，不采信实验叶自述；写 `gap/verify/**`。

## 2. 时间墙 / 资源 / 无窗（强制）

- 单 case ≤120s；整轮 ≤300s；单步 ≤30s；stall 30s（心跳 `PROGRESS` 行）。
- 每个 probe 脚本**代码内**必须：`Deadline(seconds)` 看门狗 + 每步 `dl.check()` + `finally` 清理自有临时目录。
- 资源门：进程 RSS >1024MB 或系统 avail <6144MB → 立即停手写 `BLOCKED(resource)`，不叠加负载。
- 子进程一律 `CREATE_NO_WINDOW`（`gap_common.run_no_window`）。
- 不跑 dev/live；不重启共享核/桥；不 pip 安装；不弹窗。
- **超时语义**：`PASS / FAIL / BLOCKED / UNDECIDABLE`；超时不得写成空/False/空数组，不得把 `BLOCKED/UNDECIDABLE` 报成产品红/绿。

## 3. result.json 最小 schema

```json
{
  "wp": "wp1_scale",
  "status": "PASS|FAIL|BLOCKED|UNDECIDABLE",
  "reason": "",
  "started": "ISO",
  "finished": "ISO",
  "env": {"avail_mb": 0, "rss_peak_mb": 0, "python": "..."},
  "measurements": {"<name>": {"value": 0, "unit": "s|ms|us|B|MB|count", "n": 0}},
  "samples": {"<name>": [0]},
  "selfcheck": {"<name>": {"passed": true, "evidence": {}}},
  "red_first": {"<name>": {"red_ok": true, "green_ok": true, "evidence": {}}},
  "extrapolations": {"<target>": {"kind": "measured|extrapolated|unreachable", "basis": "", "value": 0}},
  "gaps": [{"id": "GAP-xx", "priority": "P0|P1|P2", "claim": "", "evidence": ["file:line", "data"], "why_gap": "", "fix_direction": "", "verify": ""}],
  "notes": []
}
```

- `selfcheck` 必须证明**观测确实发生**（例：rows_inserted == N、query_hits > 0、reload timeOrigin 变）。
- `red_first` 每个判据两跑制：RED = 反事实断言抛 `AssertionError`；GREEN = 正向断言通过；两者同时成立才算非恒真。
- `gaps` 每条必须有 `file:line` 或可复算数据；**探测模式只产异常候选，不产结论**。

## 4. 共享口径（避免各叶各说各话）

- N 定义：`N = 索引行数（anchor 记录数）`；文档数/文件数另记 `files`。
- 延迟：同会话内 median + p95；绝对毫秒只作同会话比较，跨会话可差 ~2×（D-T4 已登记）。
- 热路径定义：`open_existing / query_id / query_path / segment_format_dedup_concat / delta_apply`；**不含首次全量构建**。
- 基线定义：首次/重建的 Ω(N) 构建；允许后台、分片、断点续跑；不得计入热路径。
- 1e4 真实文件语料来自 `exp3/_harness/corpus3.py`；1e5+ 优先用合成索引（不建真实文件），真实文件边界另标。
- CUI 只读 import：`sys.path.insert(0, r"D:\eureka_agent\modules\模块14_崔判官系统")`；不写 `modules/**`。
- `CUI-E-204` = `blob_too_large`（`cui/errors.py:49`），1MB 帧上限 = `adapters/memory/storage.py:26` / `core/journal.py:25`。
- CUI sqlite 慢的已定位根因：`adapters/sqlite/storage.py:107 PRAGMA synchronous=FULL` + 每对象 commit。

## 5. 叶交付物（每 WP）

1. `gap/<wp>/probe.py`（可经 F40 适配器单 case 执行；实现 Deadline/heartbeat/清理）。
2. `gap/<wp>/result.json`（§3 schema）。
3. `gap/<wp>/findings.md`（背景、方法、观测面/参照/触发、先红证据、数字、缺口 P0/P1/P2、外推、未闭合）。
4. `gap/<wp>/runs/**`（F40 适配器证据目录）。
5. 返回：`task_id`、状态、关键数字、缺口、文件清单。

## 6. WP 依赖与顺序

```
Wave1 (并行): wp1_scale (P0 最关键) | wp2_persist(+frame) | wp4_source
Wave2 (并行): wp5_d2 | wp6_multi | wp7_cold
Wave3: verify（只读，依赖 Wave1/2 产物）
Wave4: report_gap + spec/decision（中层整合）
```

- wp5 依赖 wp1 的索引结论与 wp4 的变更源四值语义；但可先用定向契约并行开工。
- wp6 依赖 wp1 的 sqlite 索引形态；若不可行 → 明确 `BLOCKED`，不得假装通过。
- wp7 依赖 wp1 的合成索引与 wp2 的持久化原型。

## 7. 组级验收（中层收口判据）

- 8 项必做刺探均有四值状态与证据（或明确 `BLOCKED/UNDECIDABLE` + 原因）。
- 规模结论表覆盖 1e4/1e5/1e6/1e7/1e8：实测/外推/不可达，且给出物理边界（磁盘/时间/Ω(N)）。
- 每条缺口有 P0/P1/P2 + file:line/数据 + 修复方向 + 验证方式。
- 独立核验叶复核观测面/触发/红归因/关键数字，结论写入报告。
- 整体方案含：CUI/HTM1 角色边界、变更源策略、持久化策略、四值、冷启动、工作包/顺序/依赖/验收/回退。
- 不越权裁决；开放问题选择题化并附推荐。
