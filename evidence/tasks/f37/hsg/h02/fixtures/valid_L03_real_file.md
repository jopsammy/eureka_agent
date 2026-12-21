# valid · L-03 real file evidence

- 用途：L-03 正例（真实文件 + 真实 sha256 + 正确 body_hash）。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h02.l03.real",
      "subject": {
        "kind": "checkpoint",
        "id": "C-H02-L03-REAL"
      },
      "claim_type": "closure",
      "asserted_status": "未闭合（合成 fixture；证据为真实文件）",
      "asserted_by": {
        "kind": "agent",
        "actor": "h02-fixture"
      },
      "asserted_at": "2026-10-30T11:00:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:a3c958cb116d43b095b47522ecb1e7c4ba5e4108442914b8fd923d2d3fd467ad",
      "evidence": [
        {
          "kind": "file",
          "ref": "test_reports/f37/hsg/h02/fixtures/evidence_payload.json",
          "hash": "sha256:0498b6313a268c982e4506a1cd0057774f69962ce0735576d2d6675f13637db6"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "fixture-human",
        "decided_at": "2026-10-30T11:00:00+08:00"
      },
      "valid_until": {
        "seq": 11200
      },
      "provenance": "declared"
    }
  ]
}
```
