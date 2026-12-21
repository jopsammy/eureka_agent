# F701 / E2b 证据归档（E2B_20261111）

- **归档日期**：2026-11-11
- **归档对象**：`test_reports/f701_eureka_prokaryon/e2b/` 的 E2b 报告与证据
- **归档根**：`test_reports/f701_eureka_prokaryon/archive/E2B_20261111/`
- **文件数 / 字节**：**625 files / 41,398,478 bytes**
- **归档目录树 hash**：`a6c6d84af90a43c625ef66096ce725452179123e1c9e5575d2533cb09c3ac645`
- **校验结论**：625/625 逐文件 SHA256 与清单一致，无缺失、无多余；树 hash 复算一致（见 `VERIFY.json`）
- **原位保全**：`e2b/**` **未移动、未改写**；本归档为只读快照，原处仍是唯一可运行证据源

---

## 一、归档范围（archive ← e2b）

| 归档目录 | 文件数 | 字节 | 来源（原位） | 内容 |
|---|---:|---:|---|---|
| `report/` | 19 | 1,003,657 | `e2b/report/` | `E2B_REPORT.md/.html/.CN.html`、`E2B_GATES.md`、`E2B_CORRECTIONS.md`、`CHARTS_NOTES.md`、`e2b_selfcheck.py`、`e2b_lfl_redproof.py`、`make_e2b_charts.py`、`charts/fig1–fig10*.png` |
| `verdict/` | 8 | 78,867 | `e2b/` 根 | `verdict.json/.md`、`verdict_selfcheck.py`、`verdict_scale_addendum.json`、`threshold_manifest.json`、`threshold_manifest.flat.json`、`baseline_reference.json`、`G_ROUND_GO_E2B.md` |
| `prereg/` | 1 | 4,383 | `e2b/prereg/` | `E2b_prereg.json` |
| `verify/` | 6 | 77,543 | `e2b/verify/` | GN-004 复审 base、R3、R4（`GN004_E2B_REVIEW*.md` + `GN004_E2B_VERDICT*.json`） |
| `stats/` | 3 | 190,272 | `e2b/stats/` | `e2b_stats.json`、`e2b_ablation.json`、`e2b_stats.py` |
| `obs/` | 86 | 206,802 | `e2b/obs/` | secondary AEP manifest / timing、`runs/*` 与 `f40_*` 的 JSON / MD / PY（不含 DB） |
| `sem/` | 78 | 327,972 | `e2b/sem_compare_r{1,2,3}.json` + `e2b/{baseline,treatment_v2}/sem_r{1,2,3}/` | SEM 三方对照与两臂 SEM 运行元数据（不含 DB） |
| `scale/` | 144 | 12,758,903 | `e2b/scale/` | 第一轮 N 扫描（GATES 标 `SUPERSEDED_WINDOW_MISMATCH`，保留可追溯）的 JSON 证据 |
| `scale_lfl/` | 172 | 14,506,555 | `e2b/scale_lfl/` | Tier A like-for-like 8 格 + AEP n50 的 `shard_capacity/case_meta/M2LOOP/…` JSON |
| `scale_lfl2/` | 108 | 12,243,524 | `e2b/scale_lfl2/` | Tier B A0 稳态单元 JSON（含 UNDECIDABLE 保留） |
| **合计** | **625** | **41,398,478** | | |

> `scale_lfl/`、`scale_lfl2/` 虽不在最初「scale/」字面下，但它们是 `E2B_GATES.md` G9/G9a/G9b 与 GN-004 R4 直接引用的 like-for-like / Tier B 证据，故作为 `scale/` 的兄弟包一并归档；三者同属 N 扫描证据面。

## 二、未复制项（显式，非静默）

逐条清单 = `EVIDENCE_MANIFEST_SHA256.json#not_copied`（含原因）与 `EXCLUDED_INVENTORY.json`（全量 DB / 临时 XDG / 日志 / 大 heartbeat 汇总）。

| 类别 | 数量 | 字节 | 处理 |
|---|---:|---:|---|
| 临时 XDG 根（`clean_baseline_root/`、`baseline_root/`） | 22 个根目录 | ≈ 1.51 GB | **整根不复制**（含 node_modules / opencode 缓存 / 内嵌 DB）；根路径与聚合字节见 `EXCLUDED_INVENTORY.json#temp_xdg_roots_not_copied` |
| DB 文件（`.db` / `.db-shm` / `.db-wal`） | 64 | 57,516,032 | **不复制**；逐条原处路径见 `EXCLUDED_INVENTORY.json#db_files_not_copied.files`（相对 `test_reports/f701_eureka_prokaryon/`） |
| 日志（`.log`） | 198 | 1,343,814 | **不复制**（瞬时进程输出）；复制子目录内的逐条路径在 `EVIDENCE_MANIFEST_SHA256.json#not_copied` |
| 大 heartbeat（`progress.txt` > 100 KiB） | 26 | 32,600,204 | **不复制**（心跳流，非判据）；清单见 `EXCLUDED_INVENTORY.json#large_transient_heartbeat_not_copied` |
| 其它非归档扩展（.txt ≤100 KiB 除外） | 见清单 | — | 逐条在 `not_copied` |

> DB / 临时 XDG 的**权威原处 = `test_reports/f701_eureka_prokaryon/e2b/**`**。归档只记录其路径与字节，不搬运、不改写。

## 三、复现入口

1. **受试体代码**：`modules/模块i_EurekaProkaryon/_freeze/E2B_20261111/src/`（冻结副本，见该目录 `FREEZE.md`；**不得**作为新受试体运行）。
2. **判定依据（只读）**：
   - 门限：`verdict/threshold_manifest.json` + `verdict/threshold_manifest.flat.json` + `verdict/baseline_reference.json`
   - 判定：`verdict/verdict.json` / `verdict/verdict.md`
   - 复审：`verify/GN004_E2B_REVIEW_R4.md`
   - 统计 / 图：`stats/e2b_stats.json`、`report/E2B_REPORT.md`、`report/charts/*.png`
3. **自检 / 复算脚本（原位路径，非归档内执行）**：
   ```powershell
   python "D:\eureka_agent\test_reports\f701_eureka_prokaryon\e2b\verdict_selfcheck.py"
   python "D:\eureka_agent\test_reports\f701_eureka_prokaryon\e2b\report\e2b_selfcheck.py"
   python "D:\eureka_agent\test_reports\f701_eureka_prokaryon\e2b\stats\e2b_stats.py"
   python "D:\eureka_agent\test_reports\f701_eureka_prokaryon\e2b\report\make_e2b_charts.py"
   ```
   > 上述脚本按原 `e2b/**` 路径读取输入（`verdict.json` 已钉 30 件输入 sha256）。**正式执行 / 取证**仍须经 §4.13 F40 唯一入口适配器；本归档不做运行。
4. **归档完整性复算**：
   ```powershell
   python -X utf8 "D:\eureka_agent\test_reports\f701_eureka_prokaryon\archive\E2B_20261111\verify_archive.py"
   ```
   期望：`files 625 bytes 41398478`、`tree_hash a6c6d84a…3ac645`、`RESULT: PASS`。

## 四、与 `e2b/**` 原文的对应

- `EVIDENCE_MANIFEST_SHA256.json#files[]` 每条含 `path`（归档内相对路径）、`bytes`、`sha256`、**`source`（`e2b` 内相对路径）**；逐文件可双向定位。
- 归档副本用 `copy2` 保留 mtime，便于与原文时序证据对齐（时序门判据以原文为准）。
- **`e2b/**` 保持原位、零移动、零改写**；归档与原文并存，删除归档不影响原文复现。
- `verify/` 现含 GN 复审 base / R3 / R4 三版；`e2b/verify/` **无独立 R2 文件**，故归档亦无 R2（不臆造）。

## 五、红线与边界

| 红线 | 本批 |
|---|---|
| 不写 `public/` | 未触碰 |
| 不改 F34 | 未触碰 |
| 不碰共享核 / 桥 / 23333 | 未启动任何实例、未连接 |
| 不伪造哈希 | 全部脚本对实际文件计算；`VERIFY.json` 差异为空 |
| 冻结副本不作新受试体运行 | 未运行副本 |
| 只写 freeze / archive 目录 | 仅写本目录与 `_freeze/E2B_20261111/**` |
| 不开始 FULL | 未开始 |

## 六、目录树（归档内，两级）

```
archive/E2B_20261111/
├── EVIDENCE_MANIFEST_SHA256.json
├── EXCLUDED_INVENTORY.json
├── VERIFY.json
├── README.md
├── verify_archive.py
├── report/            (19 files, incl. charts/)
├── verdict/           (8)
├── prereg/            (1)
├── verify/            (6)
├── stats/             (3)
├── obs/               (86, subdirs: f40_*, runs/)
├── sem/               (78, subdirs: root/, baseline/, treatment_v2/)
├── scale/             (144, 10 N-cells)
├── scale_lfl/         (172, 8 LFL cells + aep_*_n50 + probe)
└── scale_lfl2/        (108, Tier B cells)
```
