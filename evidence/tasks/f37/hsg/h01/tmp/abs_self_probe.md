# abs_self_probe（W3 P2 动态反例）

- 本文档 evidence.ref 指向自身的**绝对路径**（按当前仓库根计算，生成时写入）。
- 期望：`L-08@/claims/0/evidence/0/ref`（绝对路径归一化后等于当前文档绝对路径）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l08.abs_self",
      "subject": {
        "kind": "document",
        "id": "tmp/abs_self_probe.md"
      },
      "claim_type": "craft",
      "asserted_status": "证据引用自身绝对路径（动态反例）",
      "asserted_by": {
        "kind": "agent",
        "actor": "h01-fixture"
      },
      "asserted_at": "2026-10-30T12:00:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:fdc9f567d705dbaa5f3fceee3c3d8931242805c21e72e43b05aa04366254c516",
      "evidence": [
        {
          "kind": "file",
          "ref": "D:/eureka_agent/test_reports/f37/hsg/h01/tmp/abs_self_probe.md",
          "hash": "sha256:cdf79198846e24f8c5aa06d2a33a68558c1aa7b6bb59a332606337d5d8cb2343"
        }
      ],
      "authority": {
        "kind": "gn004",
        "actor": "fixture-gn004",
        "decided_at": "2026-10-30T12:01:00Z"
      },
      "valid_until": {
        "seq": 10200
      },
      "provenance": "declared"
    }
  ]
}
```
