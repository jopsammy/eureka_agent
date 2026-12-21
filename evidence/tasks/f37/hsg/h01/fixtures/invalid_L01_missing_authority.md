# invalid_L01_missing_authority（缺必填字段 → L-01）

- 期望判定：`L-01` @ `/claims/0/authority`
- 反例来源：`valid_01` 的 closure claim 删除 `authority`；L-04 会同时命中（同一根因），故 `allow_extra_rules=["L-04"]`。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l01.authority",
      "subject": {
        "kind": "checkpoint",
        "id": "C-INVALID-L01-A"
      },
      "claim_type": "closure",
      "asserted_status": "未闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "h01-fixture"
      },
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:b33b39ceaf300eba529e9cfed6b1203140a9d453ad4191ad11f8660e93a52131",
      "evidence": [
        {
          "kind": "report",
          "ref": "test_reports/f37/hsg/h01/REPORT.md",
          "hash": "sha256:cdf79198846e24f8c5aa06d2a33a68558c1aa7b6bb59a332606337d5d8cb2343"
        }
      ],
      "valid_until": {
        "seq": 10200
      },
      "provenance": "declared",
      "asserted_at": "2026-10-30T07:50:00Z"
    }
  ]
}
```
