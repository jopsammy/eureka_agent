# CH-HSG-1 1.1.0 送审包 · REPORT（三段交接）

> **性质**：可送审包 + 已完成迁移的执行证据。**未写 `public/`**。
> **判词**：`validation.json` **PASS**；`migration/EXECUTION.json` **PASS**；`migration/POSTCHECK_EXECUTION.json` **PASS**。

## 一、工程过程

1. GN-004 三轮审查（阻断 → 阻断 → 警示放行，无 SOFT_BLOCK），逐项修复：manifest 侧车、字节保真、备份、`--expect-sha`、失败双还原、rollback generation、自检 RED、文档。
2. 有界静默等待（10s×3=30s 稳定，上限 3min）→ 获得 30s+ 静默窗口（ledger mtime 03:25:31，观察期 04:17:46–04:18:16 稳定）。
3. `--expect-sha` 执行迁移：10,311 行、928 改、9,383 不变、悬空 0。
4. manifest 重建：generation 203→204、`validate_manifest.ok`、`schema_sha` 与 public 1.0.0 一致。
5. 后检：B7 `_integrity_gate = ("ok","")`；严格 uuid 校验 10,311/10,311。
6. 定稿 1.1.0 送审包（schema/fixtures/manifest/validation/red_first + 四文档）。

## 二、交接状态

- **迁移：已执行并验证**（execution PASS + postcheck PASS）。
- **1.1.0 契约：待送审**（本包），**未落 public**。
- **CH-HSG-2：awaiting_human**（未变）。

## 三、最终结果

| 项 | 结果 |
|---|---|
| 静默窗口 | 30s+ 稳定（4 次采样同 sha `b6f7cf5a…`，10,311 行） |
| 迁移 | **PASS**：928 改 / 9,383 不变 / 行数 10,311 不变 / 悬空 0 |
| 账本 | `sha256:72703490…`（迁移后） |
| manifest | generation **204**、`validate_manifest.ok=true`、`schema_sha=8492736f…`（public 1.0.0） |
| B7 | `_integrity_gate = ("ok","")` |
| U1 strict | 无 schema drift |
| 送审包 | `ch1/submission/**`（schema 4,510 B；fixture 11；ledger 10,311/0） |
| 回滚点 | `migration/backup/events.20261103T041828+0800.jsonl` + manifest 备份 + `MAPPING.applied.json` |

## 四、未闭合 / 风险

1. **落 public 后必须重建 manifest**（`schema_sha` 变化），否则 B7/U1 fail-closed；顺序见 `ACCEPTANCE §三`。
2. `rollback --backup` 不能防「选错备份」（建议后续加 `--expect-sha`）。
3. 陈旧引用（测试夹具/证据文档/日志）仅登记，不改写。
4. 迁移期间若其它支线写入，工具会 `ABORTED_LEDGER_CHANGED`；本次窗口内无写入（行数前后一致）。

## 五、产物

```
test_reports/f37/hsg/ch1/
├── submission/                 # 可送审包
│   ├── SUBMISSION.md / CHANGELOG_ENTRY.md / ROLLBACK.md / ACCEPTANCE.md / REPORT.md
│   ├── manifest.json / validation.json / red_first.json
│   ├── schema/governance_event_log.schema.json
│   ├── fixtures/*.json
│   └── tools/build_submission.py
└── migration/                  # 执行与回滚
    ├── EXECUTION.json / POSTCHECK_EXECUTION.json / POSTCHECK_SELFTEST.json
    ├── QUIET_WINDOW.json / EXECUTION_BLOCKED.json（上一轮中止记录，保留）
    ├── MAPPING.json / MAPPING.applied.json
    ├── backup/events.*.jsonl + events.manifest.*.json
    └── tools/{plan,execute,rollback,wait_quiet_window}.py
```
