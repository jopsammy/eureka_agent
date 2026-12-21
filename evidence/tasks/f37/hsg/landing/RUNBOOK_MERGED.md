# 双 CH 落位合并 RUNBOOK（批准后执行顺序）

> 适用：**CH-HSG-2**（`ch-hsg2-anchor-v1-20261102`）与 **CH-HSG-1**（`ch-hsg1-governance-event-log-20261103`）均获人类批准后。
> **本文件是动作清单，不是执行记录**；本 lane 不写 `public/`。
> **总原则**：**同一冻结窗口内完成 P2→P3→P4**；顺序颠倒或漏 P4 会让 B7/U1 立即 fail-closed。
> 快照状态见同目录 `STATUS.json`。

---

## 〇、前置（P0 / P1）

| 步 | 动作 | 写入者 | 命令/方法 | 失败回滚 | 验收断言 |
|---|---|---|---|---|---|
| **P0** | 冻结窗口：停 U1/U3 写入；记录两侧车快照 | 人类/主线程（窗口）+ Geass（快照） | `python test_reports/f37/hsg/ch1/migration/tools/execute_migration.py --check`；另记 `events.manifest.json` sha/generation | 解冻；无写入 | ledger 行数/sha 在窗口内稳定（连续 2 次采样一致）；manifest 快照留存 |
| **P1** | 落位前快照（`public/schema/**` + CHANGELOG） | Geass | 全量 sha256 快照（参照 `test_reports/f26/wp0_contract/presnap_sha256.json` 形式） | 无 | 快照文件存在且含 CHANGELOG sha |

---

## 一、P2 · CH-HSG-2 落位（6 文件）

| 项 | 内容 |
|---|---|
| 写入者 | **Geass**（`public/` 唯一授权写者） |
| 动作 | 创建 `public/schema/anchor/` → 写入 6 文件（逐字节 = `ch2/submission/schema/*`）→ `CHANGELOG.md` 粘贴 `ch2/submission/CHANGELOG_ENTRY.md`（`<PATH>` → `schema/anchor`） |
| 复算 | `python test_reports/f37/hsg/ch2/submission/tools/validate_submission.py` |
| 回滚 | 删除 `public/schema/anchor/` 6 文件 + 撤销 CHANGELOG 条目（详见 `ch2/submission/ROLLBACK.md`） |
| 验收 | ① 6 文件 sha256 = `ch2/submission/manifest.json`；② 校验器 PASS（6 schema / 12+12 fixture / 3 真实产物 / H-01 等价）；③ `public/schema/anchor/` 下无 `.tmp`/残留 |

**P2 后的只读切换（模块侧，非 public 写入）**

| 位置 | 动作 | 写入者 | 验收 |
|---|---|---|---|
| `modules/模块13…/adapters/anchor_v1.py:11 SCHEMA_REL` | draft → `public/schema/anchor/anchor.schema.json` | 模块13 owner | `load_contract()` 的 required/fields/enums 与 draft 全等（`ch2/landing/dry_run.json` 已预演） |
| `test_reports/f37/hsg/h01/tools/check_h01.py:41 SCHEMA_PATH` | draft → public（或断言字节等价） | f37 工具 owner | H-01 对 44 文档仍 0 violations |
| `modules/模块13…/validators/anchor_validate.py DEFAULT_SCHEMA` | draft → public | 模块13 owner | H-02 对 44 文档仍 0 violations |

---

## 二、P3 · CH-HSG-1 落位（schema + CHANGELOG）

| 项 | 内容 |
|---|---|
| 写入者 | **Geass** |
| 动作 | 写入 `public/schema/governance_event_log/governance_event_log.schema.json`（逐字节 = `ch1/submission/schema/…`，sha `1b9dfcdf…`）→ `CHANGELOG.md` 粘贴 `ch1/submission/CHANGELOG_ENTRY.md` |
| 复算 | `python test_reports/f37/hsg/ch1/submission/tools/build_submission.py`（对 public 1.1.0 重跑） |
| 回滚 | 删除该 schema 目录 + 撤销 CHANGELOG 条目（`ch1/submission/ROLLBACK.md §一`） |
| 验收 | ① schema sha256 = `ch1/submission/manifest.json`；② fixture 4/4 + 7/7；③ 真账本 10,311/10,311 仍通过 |

> **注意**：P3 一旦完成，`events.manifest.json.schema_sha`（当前 = public 1.0.0 的 `8492736f…`）**立即与 public 新 schema 不一致** → B7/U1 会 fail-closed。**P4 必须紧跟**。

---

## 三、P4 · manifest 重建（generation+1）

| 项 | 内容 |
|---|---|
| 写入者 | **模块1 owner（U1）**，或经授权的 Geass 代理执行；GN-004/人类复核 |
| 动作 | `build_manifest(ledger_path)` 全量重扫 → `generation = prev + 1`（204 → **205**）→ `_atomic_write_manifest` → `validate_manifest(..., ledger_path)` |
| 参考命令 | ```python -c "import sys;sys.path.insert(0,r'modules/模块1_治理事件日志');import u1_ledger_manifest as M; p=r'modules/模块1_治理事件日志/data/events.manifest.json'; old=M.load_manifest(p); d=M.build_manifest(r'modules/模块1_治理事件日志/data/events.jsonl'); d['generation']=old['generation']+1; M._atomic_write_manifest(p,d); print(M.validate_manifest(d,ledger_path=r'modules/模块1_治理事件日志/data/events.jsonl').ok)"``` |
| 回滚 | 用 P0 的 manifest 快照还原 + 校验 sha；或再重建一次（generation 继续 +1） |
| 验收 | ① `generation == 205`；② `validate_manifest.ok == True`；③ `manifest.schema_sha == sha256(public 1.1.0 schema)`；④ `committed_bytes == ledger size`、`rows == 10,311` |

---

## 四、P5 · B7 与 U1 strict 复验

| 检查 | 命令/方法 | 期望 |
|---|---|---|
| B7 完整性闸门 | `python -c "import sys;sys.path.insert(0,r'modules/模块0_核适配层');import b7_worker;print(b7_worker._integrity_gate(r'modules/模块1_治理事件日志/data/events.jsonl'))"` | `('ok', '')` |
| U1 strict schema drift | 用 U1 读取器 strict 模式（`u1_governance_ledger`）回放；或 `validate_manifest` + `schema_sha` 比对 | 无 `schema_drift` / 无 `ReplayError` |
| 新事件 id 观测 | 抽查最近 N 条 | 无非 uuid（不得再出现 `evt_*`/32hex） |

**失败回滚**：P5 任一失败 → 先回 P4 修正；仍失败 → 按 `ch1/submission/ROLLBACK.md` 回滚 schema + manifest + 账本（若账本已动）。

---

## 五、P6 · H-14 复算（public 口径）

| 项 | 内容 |
|---|---|
| 复算 | `python test_reports/f37/hsg/h14/d/tools/recheck_after_ruling.py --refresh-on-drift` |
| 期望 | 44/44；H-01 **0**；H-02 **0**；coverage 44/44；伪 0；伪造 0；fold A/B true；`verdict=PASS` |
| 口径变化 | 此前「0 violations 仅对 draft 成立」→ **本步之后改为「对 public 契约成立」**；CP-F37-SYS 需以新 as-of 重出判词 |
| 验收 | `h14/e/checkpoint/CP-F37-SYS.md` 追加「public as-of」行；`h14/d/recheck_after_ruling.json` as-of 更新；H-14f 按 `REVIEW_PACKAGE §七` 重跑断言 |

---

## 六、总验收（全部通过才可宣布落位完成）

| # | 断言 |
|---|---|
| V1 | 6 个 anchor 契约 + 1 个 event log 契约在 `public/schema/**`，sha 与各自 submission manifest 一致 |
| V2 | `CHANGELOG.md` 含两条新条目（CH-HSG-2 / CH-HSG-1），无删改他人条目 |
| V3 | `events.manifest.json` generation = 205，`validate_manifest.ok` |
| V4 | B7 `_integrity_gate = ("ok","")` |
| V5 | U1 strict 无 `schema_drift` |
| V6 | H-14 `recheck` PASS（public 口径）、CP 判词带新 as-of |
| V7 | 回滚包齐全（两份 CH 的 ROLLBACK + 账本/manifest 备份 + MAPPING.applied） |

---

## 七、失败回退总表

| 阶段 | 回退点 |
|---|---|
| P2 失败 | 删除 `public/schema/anchor/` + 撤销 CHANGELOG；模块侧路径切回 draft |
| P3 失败 | 删除 `public/schema/governance_event_log/` + 撤销 CHANGELOG；manifest 不变（仍是 204 / 1.0.0 sha） |
| P4 失败 | 还原 manifest 快照；若已写坏 → 再重建（generation 递增） |
| P5 失败 | 回 P4；仍失败 → 回滚 CH-HSG-1（schema + manifest） |
| P6 失败 | 不判绿；按 `recheck` 的漂移清单刷新后复跑（不得为绿而改文档） |
