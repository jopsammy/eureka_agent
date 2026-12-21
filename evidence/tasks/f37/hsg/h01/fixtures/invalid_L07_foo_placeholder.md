# invalid_L07_foo_placeholder（P2-2：下划线前缀不保护 → L-07）

- 期望判定：`L-07` @ `/claims/0/asserted_status`
- 说明：`foo_PLACEHOLDER` 中 `_` 不是词字符 → token `PLACEHOLDER` 命中（对照合法值 `legacy_placeholder` 不误报）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l07.foo_placeholder",
      "subject": { "kind": "document", "id": "fixtures/invalid_L07_foo_placeholder.md" },
      "claim_type": "craft",
      "asserted_status": "foo_PLACEHOLDER",
      "asserted_by": { "kind": "agent", "actor": "h01-fixture" },
      "asserted_at": "2026-10-30T10:04:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:4c307ed87c4d38864b7e15e5207baa369f8c45a840ba170e3aba51bd79778bfb",
      "evidence": [
        {
          "kind": "report",
          "ref": "test_reports/f37/hsg/h01/REPORT.md",
          "hash": "sha256:cdf79198846e24f8c5aa06d2a33a68558c1aa7b6bb59a332606337d5d8cb2343"
        }
      ],
      "authority": { "kind": "gn004", "actor": "fixture-gn004", "decided_at": "2026-10-30T10:05:00Z" },
      "valid_until": { "seq": 10200 },
      "provenance": "declared"
    }
  ]
}
```
