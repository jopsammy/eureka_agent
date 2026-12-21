# invalid_L04_closure_rule_engine（闭合类权威不足 → L-04）

- 期望判定：`L-04` @ `/claims/0/authority/kind`
- 说明：schema **允许** `authority.kind=rule_engine`（结构上合法）；L-04 是 validator 职责——闭合类必须 `human|gn004`。
- 反例来源：`valid_01` 的 closure claim 权威改成 `rule_engine`。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l04.rule_engine",
      "subject": {
        "kind": "checkpoint",
        "id": "C-INVALID-L04"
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
      "body_hash": "sha256:13a3ddf3f1d5b853e1e6c2c2c86202d6ee634825ff39b15a8d395df2a8a48e20",
      "evidence": [
        {
          "kind": "test",
          "ref": "test_reports/f37/hsg/h01/red_first.json",
          "hash": "sha256:754432b0a9626e09885007fbf7eee196899d07a3d9920d16cc89c844395f71ba"
        }
      ],
      "authority": {
        "kind": "rule_engine",
        "actor": "fixture-rule-engine",
        "decided_at": "2026-10-30T08:34:00Z"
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
