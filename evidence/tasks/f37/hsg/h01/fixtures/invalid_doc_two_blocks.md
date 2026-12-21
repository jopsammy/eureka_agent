# invalid_doc_two_blocks（两个 anchor 块 → DOC-UNIQUE）

- 期望判定：`DOC-UNIQUE` @ `/blocks/1`
- 说明：一份文档最多一个 fenced `anchor` 块；第二个块必须被拒绝（spec §5.1 文档级唯一块）。
- 第二个块只用于"块计数"，内容故意极简（校验器只解析第一个块）。

下面出现两个块：

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.doc.block1",
      "subject": {
        "kind": "document",
        "id": "fixtures/invalid_doc_two_blocks.md"
      },
      "claim_type": "craft",
      "asserted_status": "第一个块",
      "asserted_by": {
        "kind": "agent",
        "actor": "h01-fixture"
      },
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:be77d7915e0be19536e204202b2d5c4221721ff2b562730541a86e35d7833f3e",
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
        "decided_at": "2026-10-30T08:44:00Z"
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

中间正文。

```anchor
{ "note": "second block, counted only" }
```

尾部正文。
