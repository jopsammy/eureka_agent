# invalid_L08_self_reference（自指 → L-08）

- 期望判定：`L-08` @ `/claims/0/evidence/0/ref`
- 说明：证据 `ref` 指向本文件自身（`invalid_L08_self_reference.md`），属于自指；B7 注记路径（`.anchors/`、`origin=b7`）同样命中 L-08。
- 反例来源：spec I5 / L-08 的直接构造。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l08.self_ref",
      "subject": {
        "kind": "document",
        "id": "fixtures/invalid_L08_self_reference.md"
      },
      "claim_type": "craft",
      "asserted_status": "记录自指拒绝路径",
      "asserted_by": {
        "kind": "agent",
        "actor": "h01-fixture"
      },
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:6eaf3a693d871ae80500d41f5c3fa577a52d6de9d1e03f13279ba8d6661d640c",
      "evidence": [
        {
          "kind": "file",
          "ref": "invalid_L08_self_reference.md",
          "hash": "sha256:cdf79198846e24f8c5aa06d2a33a68558c1aa7b6bb59a332606337d5d8cb2343"
        }
      ],
      "authority": {
        "kind": "gn004",
        "actor": "fixture-gn004",
        "decided_at": "2026-10-30T08:40:00Z"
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
