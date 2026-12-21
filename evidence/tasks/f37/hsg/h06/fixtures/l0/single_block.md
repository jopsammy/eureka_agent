# L0 单块合法 fixture

- 期望：1 个 fenced `anchor` 块，2 条 claims。
- 用途：证明 L0 显式声明块提取（provenance=declared、proposal_only=false）。

正文只是承载说明，不构成声明。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h06.l0.single.closure",
      "subject": { "kind": "checkpoint", "id": "C-HSG-15" },
      "claim_type": "closure",
      "asserted_status": "未闭合",
      "asserted_by": { "kind": "agent", "actor": "h06-fixture" },
      "asserted_at": "2026-10-30T10:00:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "evidence": [
        {
          "kind": "report",
          "ref": "test_reports/f37/hsg/h06/REPORT.md",
          "hash": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        }
      ],
      "authority": {
        "kind": "gn004",
        "actor": "gn004-fixture",
        "decided_at": "2026-10-30T10:05:00Z"
      },
      "valid_until": { "seq": 1 },
      "provenance": "declared"
    },
    {
      "id": "h06.l0.single.craft",
      "subject": { "kind": "document", "id": "fixtures/l0/single_block.md" },
      "claim_type": "craft",
      "asserted_status": "L0 提取演示",
      "asserted_by": { "kind": "agent", "actor": "h06-fixture" },
      "asserted_at": "2026-10-30T10:00:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "evidence": [
        {
          "kind": "test",
          "ref": "test_reports/f37/hsg/h06/evidence.json",
          "hash": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "fixture-human",
        "decided_at": "2026-10-30T10:06:00Z"
      },
      "valid_until": { "time": "2026-11-30T00:00:00Z" },
      "provenance": "declared"
    }
  ]
}
```

尾部正文。
