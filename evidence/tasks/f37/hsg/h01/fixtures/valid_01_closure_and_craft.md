# valid_01 · closure + craft（合法）

- 用途：H-01 双通过之合法 fixture #1；also the GREEN side of `red_first.json`.
- scope：`f37/homura-s-gun`（canonical，注册表命中）。
- 覆盖：closure（human 权威 + `valid_until.seq` + generation 1）与 craft（gn004 权威 + `valid_until.time`）。
- 合成数据：不声明任何真实闭合。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.valid01.closure",
      "subject": {
        "kind": "checkpoint",
        "id": "C-VALID-01"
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
      "body_hash": "sha256:3827151994b939ce477ca0546c1d3b0ee634b156e10b90a594ae978eaa8eb37c",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/hsg/h01/fixtures/evidence_payload_a.json",
          "hash": "sha256:de9ba61de7d33f96689fd2ae5d4e3b938f9671c4e6416129bbda1423ee7e083f"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "fixture-human",
        "decided_at": "2026-10-30T08:10:00Z"
      },
      "valid_until": {
        "seq": 10200
      },
      "provenance": "declared",
      "asserted_at": "2026-10-30T07:50:00Z"
    },
    {
      "id": "f37.hsg.h01.valid01.craft",
      "subject": {
        "kind": "document",
        "id": "fixtures/valid_01_closure_and_craft.md"
      },
      "claim_type": "craft",
      "asserted_status": "记录 body_hash 剔除块规则",
      "asserted_by": {
        "kind": "agent",
        "actor": "h01-fixture"
      },
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:3827151994b939ce477ca0546c1d3b0ee634b156e10b90a594ae978eaa8eb37c",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/hsg/h01/fixtures/evidence_payload_a.json",
          "hash": "sha256:de9ba61de7d33f96689fd2ae5d4e3b938f9671c4e6416129bbda1423ee7e083f"
        }
      ],
      "authority": {
        "kind": "gn004",
        "actor": "fixture-gn004",
        "decided_at": "2026-10-30T08:12:00Z"
      },
      "valid_until": {
        "time": "2026-11-30T00:00:00Z"
      },
      "provenance": "declared",
      "asserted_at": "2026-10-30T07:50:00Z"
    }
  ]
}
```
