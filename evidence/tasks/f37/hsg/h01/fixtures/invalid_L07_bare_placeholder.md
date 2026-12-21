# invalid_L07_bare_placeholder（裸 PLACEHOLDER token → L-07，词边界正例）

- 期望判定：`L-07` @ `/claims/0/asserted_status`
- 说明：P1-4 要求 token **词边界**匹配：裸 `PLACEHOLDER`（左右无字母数字/下划线）必须拒绝；而合法词 `legacy_placeholder`（下划线粘连）不得误报（见 `valid_03_legacy_archived.md`）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l07.bare",
      "subject": { "kind": "document", "id": "fixtures/invalid_L07_bare_placeholder.md" },
      "claim_type": "craft",
      "asserted_status": "PLACEHOLDER",
      "asserted_by": { "kind": "agent", "actor": "h01-fixture" },
      "asserted_at": "2026-10-30T09:06:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:cc824ed85677e42d4e2a40297c861892750b161773aacbee3d119e8fbea9c7dc",
      "evidence": [
        {
          "kind": "report",
          "ref": "test_reports/f37/hsg/h01/REPORT.md",
          "hash": "sha256:cdf79198846e24f8c5aa06d2a33a68558c1aa7b6bb59a332606337d5d8cb2343"
        }
      ],
      "authority": { "kind": "gn004", "actor": "fixture-gn004", "decided_at": "2026-10-30T09:07:00Z" },
      "valid_until": { "seq": 10200 },
      "provenance": "declared"
    }
  ]
}
```
