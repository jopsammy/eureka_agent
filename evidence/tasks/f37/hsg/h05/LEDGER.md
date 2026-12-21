# H-05 · LEDGER

> 叶：`f37-homura-s-gun / W1 / H-05`；拉起方：GL-0。**本叶不宣称 H-05 / W1 / F37 闭合。**

## 1. 台账

| 字段 | 值 |
|---|---|
| 任务 | legacy 86 分类/隔离（只读）；**续接：W1 P1 裁决 legacy=B（强并入 anchor/v1）** |
| subagent_type | `general`（叶） |
| task_id | `ses_e75f3b07affeUXC9vd176Tw0Zb`（GL-0 于 2026-10-30 回填；source = task 工具返回） |
| 父层 | GL-0（组级语义层） |
| 写面（唯一） | `D:\eureka_agent\test_reports\f37\hsg\h05\**` |
| 状态（三值） | **证据具备、未单独闭合**：本叶证据已产出并通过自检；待独立复核 / 人类签收 |
| W1 状态 | **已闭合（CAUTION-PASS，P0=0 / P1=0）**；不因 W1 闭合而等同 H-05 叶任务闭合 |
| 判据签收 | **C-HSG-6 / C-HSG-17 未签收**（本叶不代签收） |
| `[V]` / 人类裁决点 | 分类表人类复核、封存窗口授权 —— 均未发生，返回上级 |
| 回退点 | 只读，无产品改动；删 h05 产物即可 |

### 禁止面遵守

- 未写 `.anchors/`、`modules/模块1_治理事件日志/data/**`、`public/**`、共享核/桥/b7。
- 未跑 live、未弹可见窗（纯本地 python，无子进程）、未提交 git。
- 未执行 `seal_anchors.py --apply`；仅 dry-run（假 token，明示 NON-AUTHORITATIVE）。

## 2. 产物

| 类型 | 路径 | 说明 |
|---|---|---|
| 分类器 | `tools/classify_legacy.py` | 只读；RED/GREEN/verify 模式；deadline 90s |
| 封存脚本 | `tools/seal_anchors.py` | 必须 `--human-window`；默认 dry-run；未执行写模式 |
| 草案校验 | `tools/validate_draft.py` | jsonschema + H-01 豁免 + 真实哈希 + 红先证 |
| 分类表 | `legacy_classification.json` | 86 行 + buckets/cross/ledger/integrity |
| 分类表 CSV | `legacy_classification.csv` | utf-8-sig；**桶信息只在此/JSON** |
| 归档草案 | `legacy-86.anchor.draft.md` | 唯一 ```anchor 块；86 claims；B 方案；不写 `.anchors` |
| 归档方案 | `ARCHIVE_PLAN.md` | 只读封存 / tombstone / 恢复 / 回退 |
| 归因 | `attribution.json` | 940/995/1,032/20/6,498 等整数 |
| 完整性前 | `integrity_before.json` | 87 文件 + 账本 SHA256 |
| 完整性后 | `integrity_after.json` | 同上（未变） |
| 分类红先证 | `red_first.json` / `red_first_red.json` | RED 失败 + GREEN 通过 |
| 草案红先证 | `red_first_draft.json` | archived→active 被拒（L-04/L-08） |
| 草案结果 | `validate_draft_result.json` | 86 claims / schema / buckets / status / body_hash |
| H-01 联调 | `check_h01_result.json` | `--files` 结果（0 violations） |
| 临时副本 | `tmp/red_mutated_classification.json`、`tmp/red_mutated_draft.md` | 仅红先证用；未碰受保护路径 |
| 报告 | `REPORT.md` | 三段交接 + 复算公式 + 差异 + 三值 |

## 3. 证据与命令

| 命令 | 退出码 | 关键输出 |
|---|---|---|
| `python test_reports/f37/hsg/h05/tools/classify_legacy.py --red` | 0 | `RED_CONFIRMED`；`legacy_open=13 != 12`、`legacy_unbacked=11 != 12` |
| `python test_reports/f37/hsg/h05/tools/classify_legacy.py` | 0 | 62/12/12；status 74/8/4；`integrity_unchanged=true` |
| `python test_reports/f37/hsg/h01/tools/check_h01.py --files test_reports/f37/hsg/h05/legacy-86.anchor.draft.md` | 0 | `violations=0 rules=[]`（H-01 联调硬证据） |
| `python test_reports/f37/hsg/h05/tools/validate_draft.py` | 0 | 86 claims / 14 fields / schema_ok / h01_violations=0 / PASS |
| `python test_reports/f37/hsg/h05/tools/validate_draft.py --red` | 0 | `RED_CONFIRMED`；L-04@authority + L-08 |
| `python test_reports/f37/hsg/h05/tools/seal_anchors.py --human-window DRYRUN-NOT-AUTHORITATIVE` | 0 | dry-run；`writes=[]`、`deletes=false` |
| `python test_reports/f37/hsg/h05/tools/seal_anchors.py`（无 token） | 2 | `refused: --human-window required` |

## 4. 完整性

- 目录文件：**87**（86 `*.json` + `.gitkeep`）。
- 账本：5,062,364 B；SHA256 `225a7d74c6974cd3c24dd04f8995d4c96646c899435907cef015cc779ee6e46f`。
- before == after（`anchor_files` 全等 + `ledger.sha256` 全等）。

## 5. 未闭合项 / 风险

1. **H-05 叶任务证据具备、未单独闭合**：W1 已闭合（CAUTION-PASS，P0=0/P1=0），但 H-05 本身仍待独立复核 / 人类签收；C-HSG-6/17 未签收。
2. **spec 6,480 vs 复算 6,486（Δ+6）/ 6,498（含 12 B7 行）**：账本 append-only，差异已如实登记，未凑数。
3. **940/995 未治愈**：写侧 `CH-HSG-1` 未批；本叶仅只读归因。
4. **`.anchors` 封存未执行**：需人类授权窗口单次写；恢复路径为方案，未经演练（H-12 负责演练）。
5. **草案不可直接生效**：虽然 `body_hash` / `evidence.hash` / `valid_until.dependency` 已是真实 sha256、H-01 0 violations，但 `status=archived`、`authority.kind=none`；须人类复核 + Homura 正式化后才可进入活跃集。
6. **W2 复核确认（仅文档）**：当前草案/结果文件数值一致（86 claims、62/12/12、74/8/4、真实 sha256、0 violations），本次未重跑分类、未写 `.anchors`、未改草案/校验器/分类。
