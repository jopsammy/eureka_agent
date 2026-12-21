# invalid_L02_unknown_scope（scope 不在注册表 → L-02）

- 期望判定：`L-02` @ `/scope`
- 说明：`f99/unknown-line` 通过 schema 的**格式**约束，但不在 `scopes.yaml`；证明 L-02 由注册表判定（schema 不复制枚举）。
- 反例来源：`valid_01` 的 scope 改成未注册值。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f99/unknown-line",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l02.scope",
      "subject": {
        "kind": "checkpoint",
        "id": "C-INVALID-L02"
      },
      "claim_type": "craft",
      "asserted_status": "记录未知 scope 拒绝路径",
      "asserted_by": {
        "kind": "agent",
        "actor": "h01-fixture"
      },
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:7489baf7aa20ca772b4d800a0470cf02d0f7856d3c0ae1085a9893476d40f9b0",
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
        "decided_at": "2026-10-30T08:32:00Z"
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
