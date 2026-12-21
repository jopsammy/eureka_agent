# F37 双 CH 落位执行记录（run_20261103）

> 执行 lane：S5 W1 · F37「双 CH 落位」独立闭包（无 dev）。
> 人类授权（2026-11-03 会话内）：「批准 CH-HSG-1（`ch-hsg1-governance-event-log-20261103`）与 CH-HSG-2（`ch-hsg2-anchor-v1-20261102`），并按 `RUNBOOK_MERGED.md` 在同一冻结窗口落位。」治理库两份 submission 仍显示 `awaiting_human`，按人类指令以会话内批准为准，已在 P2/P3 证据中记录。
> 总判：**P0–P6 全部完成；V1–V7 全绿（`acceptance.json.all_pass = true`）**。

---

## 一、结果摘要

| 项 | 落位前 | 落位后 |
|---|---|---|
| ledger rows | 10,338 | 10,338（窗口内零写入） |
| ledger sha256 | `54a66b37…007a` | 同左 |
| manifest generation | 231 | **232** |
| manifest schema_sha | `8492736f…`（public 1.0.0 扁平） | **`1b9dfcdf…`（public 1.1.0）** |
| public anchor 契约 | 无 | `public/schema/anchor/` 6 文件 1.0.0 |
| public event log 契约 | `governance_event_log.schema.json` 1.0.0（扁平） | 新增家族子目录 1.1.0 |
| CHANGELOG | `9710920D…` | `FA78CF3A…`（+2 条目，既有条目零删改） |

> **RUNBOOK 期望值漂移（已登记）**：RUNBOOK 写 10,311 行 / generation 204→205；落位时实际 10,338 行 / 231→232。按 AGENTS §4.17 以实际值对账，见 `p0_freeze.json.expected_value_drift`。

---

## 二、逐步骤（命令 + 原始输出）

| 步 | 动作 | 命令 / 证据 | 结果 |
|---|---|---|---|
| **P0** | 冻结窗口 + 快照 | `p0_freeze.json`；3 次采样（5s 间隔）行数/sha 全同 | 稳定；`last_event=06:58:25`；无 dev 端口 |
| **P1** | 落位前快照 | `python snapshot_public.py pre` → `snapshots/presnap_sha256.json` | 24 文件；CHANGELOG `9710920D…` |
| **P2** | Geass 落位 CH-HSG-2 | Geass task `ses_e614f54eaffeFUus3tp1wW9gcI`；`verify_landing.py`；`run_p2_validate.py` → `steps/P2_*.log` | 6/6 byte-identical；validator PASS（12+12 / 3 real / H01 等价 / red PASS） |
| **P2b** | 只读路径切换 | 模块13 `SCHEMA_REL`、`anchor_validate.DEFAULT_SCHEMA`、`check_h01.SCHEMA_PATH` → public/anchor | H-01 44 文件 0 violations；适配器 required/fields/enums 与 draft 全等 |
| **P3** | Geass 落位 CH-HSG-1 | Geass task `ses_e614be695ffe9XoNHpLBG810qE`；`steps/P3_verify.log` | sha `1b9dfcdf…`；CHANGELOG 两条目、占位符 0 残留 |
| **P3b** | 复算 | `python test_reports/f37/hsg/ch1/submission/tools/build_submission.py` → `steps/P3_build_submission.log` | PASS：4/4 + 7/7；ledger **10,338/10,338**；red 2/2 |
| **P3c** | U1 路径适配（RUNBOOK 缺口） | `u1_governance_ledger._SCHEMA_PATH` / `u1_ledger_manifest._SCHEMA_PATH` / `tools/ledger_audit.py` → 家族子目录 | 见变更档 `.trae/documents/20261103_模块0_F37_双CH落位执行与U1路径适配.md` |
| **P4** | manifest 重建 | 见 `steps/P4_manifest_rebuild.log` | gen **232**；`schema_sha=1b9dfcdf…`；`committed_bytes=5144964=账本字节`；rows 10,338；`validate_ok=true` |
| **P5** | B7 / U1 strict / 事件 id | `steps/P5_*.log` | B7 `("ok","")`；U1 strict 10,338/10,338、drift=false、bad_lines=0；尾 200 事件 id 全 uuid |
| **P6** | H-14 复算 | `recheck_after_ruling.py --refresh-on-drift` → `steps/P6_*.log`；`h14/d/recheck_after_ruling.json` | 44/44、H-01=0、H-02=0、coverage 44/44、伪 0、伪造 0、fold A/B true、`verdict=PASS`；drift 3→0（外部 f27/f34 证据漂移刷新） |
| **P6b** | CP 判词 | `h14/e/checkpoint/CP-F37-SYS.md §九` | 追加 public as-of `2026-11-03T08:03:01+08:00` |

---

## 三、总验收 V1–V7（`acceptance.json`）

| # | 断言 | 结果 | 证据 |
|---|---|---|---|
| **V1** | 6 anchor + 1 event log 契约在 `public/schema/**`，sha 与 submission manifest 一致 | **PASS** | `acceptance.json.checks.V1` |
| **V2** | CHANGELOG 含 CH-HSG-2 / CH-HSG-1 两条；剥离新增块后 sha == 落位前快照 | **PASS** | `checks.V2`（`stripped_equals_presnap=true`） |
| **V3** | manifest generation=232、`validate_manifest.ok`、schema_sha/bytes/rows 对账 | **PASS** | `checks.V3` |
| **V4** | B7 `_integrity_gate = ("ok","")` | **PASS** | `checks.V4` |
| **V5** | U1 strict 无 `schema_drift`（10,338/10,338） | **PASS** | `checks.V5` |
| **V6** | H-14 recheck PASS（public 口径）；CP 判词带新 as-of | **PASS** | `checks.V6` |
| **V7** | 回滚包齐全（两份 ROLLBACK + manifest/账本备份 + MAPPING.applied + 前后快照） | **PASS** | `checks.V7` |

---

## 四、关键决策 / 偏差（须人类知悉）

1. **U1 契约路径适配（RUNBOOK 未列）**：U1 原 `_SCHEMA_PATH` 指向扁平旧 1.0.0；若只落家族子目录，P4 后 B7/U1 会 `schema_drift` fail-closed。已把 U1 两处常量（+审计工具）切到 `public/schema/governance_event_log/governance_event_log.schema.json`，并同窗口重建 manifest。变更档 = `.trae/documents/20261103_模块0_F37_双CH落位执行与U1路径适配.md`。
2. **根级扁平旧契约保留**：`public/schema/governance_event_log.schema.json`（1.0.0）**未删除**。public 删除需人类单独授权；当前运行时已无消费者（U1 已切子目录），但存在「同一契约两份文件」的双源隐患，建议后续由人类裁决删除或加 deprecation 注记。
3. **期望值漂移**：RUNBOOK 10,311/204→205 为旧快照；实际 10,338/231→232，已按现状对账。
4. **治理库状态**：两份 CH 仍 `awaiting_human`；本次按人类会话内批准执行并留痕（Geass 报告中已记录）。

---

## 五、回滚

| 范围 | 动作 |
|---|---|
| CH-HSG-2 | 删 `public/schema/anchor/` 6 文件 + 撤 CHANGELOG 条目（`ch2/submission/ROLLBACK.md`） |
| CH-HSG-1 | 删 `public/schema/governance_event_log/` + 撤 CHANGELOG 条目（`ch1/submission/ROLLBACK.md §一`） |
| manifest | 用 `backup/events.manifest.pre.json` 还原，或再重建（generation 递增）；当前可重复 P4 脚本 |
| 账本 | `backup/events.pre.jsonl`（sha `54a66b37…`；本次未改账本） |
| 代码路径 | 模块13/H-01/H-02/U1/`tools/ledger_audit.py` 常量回切 draft/扁平路径 |

---

## 六、目录

```
run_20261103/
├── README.md                  # 本文件
├── p0_freeze.json             # P0 冻结窗口与前后 manifest 快照
├── acceptance.json            # V1–V7 机器判据
├── verify_landing.py          # sha 对账工具
├── run_p2_validate.py         # 以 public 副本跑 CH-HSG-2 校验器
├── check_adapter_equiv.py     # 模块13 适配器等价
├── snapshot_public.py         # public/schema 全量快照
├── snapshots/{presnap,post}_sha256.json
├── backup/{events.manifest.pre.json, events.pre.jsonl, ch1_submission/*}
└── steps/                     # 每步日志与中间 JSON
```
