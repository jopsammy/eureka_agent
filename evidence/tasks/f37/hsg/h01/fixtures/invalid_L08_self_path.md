# invalid_L08_self_path（引用自身仓库相对路径 → L-08）

- 期望判定：`L-08` @ `/claims/0/evidence/0/ref`
- 文档 repo 相对路径 = `test_reports/f37/hsg/h01/fixtures/invalid_L08_self_path.md`；evidence `ref` 与之**完全相等** → self。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.invalid.l08.self_path",
      "subject": { "kind": "document", "id": "fixtures/invalid_L08_self_path.md" },
      "claim_type": "craft",
      "asserted_status": "证据引用自身路径",
      "asserted_by": { "kind": "agent", "actor": "h01-fixture" },
      "asserted_at": "2026-10-30T11:02:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:936fcfe6de839bec60acab1e39f941b22a0d2fb4184605109c7a854881be4063",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/hsg/h01/fixtures/invalid_L08_self_path.md",
          "hash": "sha256:cdf79198846e24f8c5aa06d2a33a68558c1aa7b6bb59a332606337d5d8cb2343"
        }
      ],
      "authority": { "kind": "gn004", "actor": "fixture-gn004", "decided_at": "2026-10-30T11:03:00Z" },
      "valid_until": { "seq": 10200 },
      "provenance": "declared"
    }
  ]
}
```
