# invalid_L07_placeholder（占位/模板文本 → L-07）

- 期望判定：`L-07` @ `/claims/0/asserted_status`
- 说明：`asserted_status` 保留模板占位 `<asserted-status-text>`；结构合法但内容未正式化。
- 反例来源：H-04 模板占位符未替换的典型形态（spec L-07）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l07.placeholder",
      "subject": {
        "kind": "document",
        "id": "fixtures/invalid_L07_placeholder.md"
      },
      "claim_type": "craft",
      "asserted_status": "<asserted-status-text>",
      "asserted_by": {
        "kind": "agent",
        "actor": "h01-fixture"
      },
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:70f85167fed93ec3a5ad784ec6fbdc7747a5aa36a6e9813a673683ec7368736f",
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
        "decided_at": "2026-10-30T08:38:00Z"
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
