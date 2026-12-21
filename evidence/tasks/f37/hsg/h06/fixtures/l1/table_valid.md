# L1 Markdown 表格 fixture（字段齐全）

- 期望：2 条 structured claims；表头映射到 anchor/v1 claim 字段；`scope` 列作为文档级提示。

| id | subject | claim_type | asserted_status | asserted_by | asserted_at | generation | supersedes | status | body_hash | evidence | authority | valid_until | provenance | scope |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h06.l1.table.closure | {"kind": "checkpoint", "id": "C-HSG-15"} | closure | 未闭合 | {"kind": "agent", "actor": "table-fixture"} | 2026-10-30T10:00:00Z | 1 | null | declared | sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa | [{"kind": "report", "ref": "test_reports/f37/hsg/h06/REPORT.md", "hash": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}] | {"kind": "gn004", "actor": "gn004-fixture", "decided_at": "2026-10-30T10:05:00Z"} | {"seq": 1} | structured | f37/homura-s-gun |
| h06.l1.table.craft | {"kind": "document", "id": "fixtures/l1/table_valid.md"} | craft | 表格适配器演示 | {"kind": "agent", "actor": "table-fixture"} | 2026-10-30T10:00:00Z | 1 | null | declared | sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa | [{"kind": "test", "ref": "test_reports/f37/hsg/h06/evidence.json", "hash": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"}] | {"kind": "human", "actor": "fixture-human", "decided_at": "2026-10-30T10:06:00Z"} | {"time": "2026-11-30T00:00:00Z"} | structured | f37/homura-s-gun |
