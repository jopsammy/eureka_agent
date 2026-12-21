# invalid_L01_top_extra_field（顶层额外字段 → L-01）

- 期望判定：`L-01` @ `/schema_path`
- 说明：`anchor/v1` 顶层只允许 `schema` / `scope` / `claims`（`additionalProperties:false`）。本 fixture 复刻 H-04 模板当前的 `schema_path` 字段，用于精确暴露该模板与最终 schema 的不一致（见 `PROPOSAL.md` P-1）。

```anchor
{
  "schema": "anchor/v1",
  "schema_path": "test_reports/f37/hsg/h01/draft/anchor.schema.json",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l01.extra",
      "subject": {
        "kind": "document",
        "id": "fixtures/invalid_L01_top_extra_field.md"
      },
      "claim_type": "craft",
      "asserted_status": "记录顶层额外字段拒绝路径",
      "asserted_by": {
        "kind": "agent",
        "actor": "h01-fixture"
      },
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:7de36068cc63e5eb72e4436183590edb4554e7202172a41c8b384d8ea07f140c",
      "evidence": [
        {
          "kind": "report",
          "ref": "test_reports/f37/hsg/h01/REPORT.md",
          "hash": "sha256:cdf79198846e24f8c5aa06d2a33a68558c1aa7b6bb59a332606337d5d8cb2343"
        }
      ],
      "authority": {
        "kind": "gn004",
        "actor": "fixture-gn004",
        "decided_at": "2026-10-30T08:46:00Z"
      },
      "valid_until": {
        "seq": 10200
      },
      "provenance": "declared",
      "asserted_at": "2026-10-30T07:50:00Z"
    }
  ]
}
```
