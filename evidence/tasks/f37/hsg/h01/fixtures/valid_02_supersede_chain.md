# valid_02 · alias scope + supersedes 链 + non-closure rule_engine（合法）

- 用途：H-01 双通过之合法 fixture #2。
- scope：`eureka/f34`（**alias 形态**，注册表 `f34` 的 alias 命中 → L-02 通过；证明 L-02 读注册表而非前缀猜测）。
- 覆盖：closure generation 3 + `supersedes` 字符串 + `valid_until.dependency`；coverage 类使用 `authority=rule_engine`（**非闭合类不触发 L-04**）。
- 合成数据：不声明任何真实闭合。

```anchor
{
  "schema": "anchor/v1",
  "scope": "eureka/f34",
  "claims": [
    {
      "id": "f34.hangguard.closure",
      "subject": {
        "kind": "checkpoint",
        "id": "C-F34-1"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "f34-drafter"
      },
      "generation": 3,
      "supersedes": "f34.hangguard.closure.g2",
      "status": "closed",
      "body_hash": "sha256:118ae0dca3bfe3385e19fa8040b5af24b6f9c2580b8a0d43e07b9e82938a5814",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/hsg/h01/fixtures/evidence_payload_b.json",
          "hash": "sha256:2e2d6dfa295453b91f32dbf6ce7dddfb2f9ec48d5e5814d742555dd615bd0b43"
        }
      ],
      "authority": {
        "kind": "gn004",
        "actor": "fixture-gn004",
        "decided_at": "2026-10-30T08:20:00Z"
      },
      "valid_until": {
        "dependency": "sha256:2e2d6dfa295453b91f32dbf6ce7dddfb2f9ec48d5e5814d742555dd615bd0b43"
      },
      "provenance": "declared",
      "asserted_at": "2026-10-30T07:50:00Z"
    },
    {
      "id": "f34.hangguard.coverage",
      "subject": {
        "kind": "task",
        "id": "T-F34-COVERAGE"
      },
      "claim_type": "coverage",
      "asserted_status": "12/12 用例覆盖",
      "asserted_by": {
        "kind": "system",
        "actor": "fixture-collector"
      },
      "generation": 1,
      "supersedes": null,
      "status": "active",
      "body_hash": "sha256:118ae0dca3bfe3385e19fa8040b5af24b6f9c2580b8a0d43e07b9e82938a5814",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/hsg/h01/fixtures/evidence_payload_b.json",
          "hash": "sha256:2e2d6dfa295453b91f32dbf6ce7dddfb2f9ec48d5e5814d742555dd615bd0b43"
        }
      ],
      "authority": {
        "kind": "rule_engine",
        "actor": "fixture-rule-engine",
        "decided_at": "2026-10-30T08:21:00Z"
      },
      "valid_until": {
        "seq": 10300
      },
      "provenance": "structured",
      "asserted_at": "2026-10-30T07:50:00Z"
    }
  ]
}
```
