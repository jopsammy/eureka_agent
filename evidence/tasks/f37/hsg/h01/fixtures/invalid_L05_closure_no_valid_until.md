# invalid_L05_closure_no_valid_until（闭合类无时效 → L-05）

- 期望判定：`L-05` @ `/claims/0/valid_until`
- 说明：`valid_until` 同时是 schema 必填（故 `L-01` @ 同一 pointer 也会出现）。本 fixture 刻意让 validator 的**闭合类标签 L-05** 生效，以便 fix 指引精确到“闭合不得永久有效”。`allow_extra_rules=["L-01"]`。
- 反例来源：`valid_01` 的 closure claim 删除 `valid_until`。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l05.no_window",
      "subject": {
        "kind": "checkpoint",
        "id": "C-INVALID-L05"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "h01-fixture"
      },
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:041cf9eebfb332ede33ee51ac8091b6242b11180771d1ad20e833beaa3eaf1e0",
      "evidence": [
        {
          "kind": "report",
          "ref": "test_reports/f37/hsg/h01/REPORT.md",
          "hash": "sha256:cdf79198846e24f8c5aa06d2a33a68558c1aa7b6bb59a332606337d5d8cb2343"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "fixture-human",
        "decided_at": "2026-10-30T08:36:00Z"
      },
      "provenance": "declared",
      "asserted_at": "2026-10-30T07:50:00Z"
    }
  ]
}
```
