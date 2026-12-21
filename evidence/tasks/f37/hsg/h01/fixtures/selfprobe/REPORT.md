# valid_selfprobe · 同名不同路径（合法）

- 文档 basename：`REPORT.md`（位于 `fixtures/selfprobe/`）。
- evidence 指向**另一目录**的同名真实文件 `test_reports/f37/hsg/h01/fixtures/other/REPORT.md`（真实 sha256）。
- 旧 L-08 逻辑（`endswith("/" + base)`）会把它误判为自指；P1-1 修复后应 **PASS**。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.selfprobe.same_basename",
      "subject": { "kind": "document", "id": "fixtures/other/REPORT.md" },
      "claim_type": "craft",
      "asserted_status": "同名不同路径的合法证据引用",
      "asserted_by": { "kind": "agent", "actor": "h01-fixture" },
      "asserted_at": "2026-10-30T11:00:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:3548fc2fe25d4ea44d4a0be6f8f79059a701cf43d9d5e6ec1e35b4f75a4e09b1",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/hsg/h01/fixtures/other/REPORT.md",
          "hash": "sha256:3253ba064daeafc08a0e103576947d32245f5959e18f493168960b50e2025640"
        }
      ],
      "authority": { "kind": "gn004", "actor": "fixture-gn004", "decided_at": "2026-10-30T11:01:00Z" },
      "valid_until": { "seq": 10200 },
      "provenance": "declared"
    }
  ]
}
```
