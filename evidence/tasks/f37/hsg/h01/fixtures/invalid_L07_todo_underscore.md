# invalid_L07_todo_underscore（P2-2：`_` 不作词字符 → L-07）

- 期望判定：`L-07` @ `/claims/0/asserted_status`
- 说明：`TODO_value` 中 `_` 是分隔符而非词字符 → token `TODO` 命中。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l07.todo_underscore",
      "subject": { "kind": "document", "id": "fixtures/invalid_L07_todo_underscore.md" },
      "claim_type": "craft",
      "asserted_status": "TODO_value",
      "asserted_by": { "kind": "agent", "actor": "h01-fixture" },
      "asserted_at": "2026-10-30T10:02:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:5025f12ca40bb3a61751a7e24693fd6157d076748c50e9270da8a0b72b3a2ec4",
      "evidence": [
        {
          "kind": "report",
          "ref": "test_reports/f37/hsg/h01/REPORT.md",
          "hash": "sha256:cdf79198846e24f8c5aa06d2a33a68558c1aa7b6bb59a332606337d5d8cb2343"
        }
      ],
      "authority": { "kind": "gn004", "actor": "fixture-gn004", "decided_at": "2026-10-30T10:03:00Z" },
      "valid_until": { "seq": 10200 },
      "provenance": "declared"
    }
  ]
}
```
