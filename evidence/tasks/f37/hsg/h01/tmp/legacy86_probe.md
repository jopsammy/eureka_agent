# legacy 86 probe（H-05 兼容冒烟，非 fixture）

- 目的：证明 `anchor/v1` + `is_archived_legacy` 可承载 86 条 legacy archived claim。
- evidence 指向仓库内**真实** `.anchors/*.json`（只读），hash 由磁盘复算 → H-02 L-03 严格模式应为 0 violations。
- 数据为合成分类，不代表真实迁移结果。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/b7",
  "claims": [
    {
      "id": "f37.b7.legacy.001",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-001"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #1）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/b8_d1_step6.json",
          "hash": "sha256:85c0a7994e1bca5f9754e1f244bb4d3eb998442f4efe260bdccfdae5698482c1"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:85c0a7994e1bca5f9754e1f244bb4d3eb998442f4efe260bdccfdae5698482c1"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.002",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-002"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #2）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/d10_final.json",
          "hash": "sha256:83d8e0d7cdeff1881fce09a177141e4d1b15a5395246fe8b17cffa22ae1eb15a"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:83d8e0d7cdeff1881fce09a177141e4d1b15a5395246fe8b17cffa22ae1eb15a"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.003",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-003"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #3）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/d9_recon.json",
          "hash": "sha256:39830d40d736ef6e18dc46d176cd566582fd980e02ba14533eb7631790a26103"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:39830d40d736ef6e18dc46d176cd566582fd980e02ba14533eb7631790a26103"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.004",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-004"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #4）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/d9_recon_r2.json",
          "hash": "sha256:52fe508a8f2ed91266fa27003d97ac5607309c1d9b9326c656902d1ea16acd52"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:52fe508a8f2ed91266fa27003d97ac5607309c1d9b9326c656902d1ea16acd52"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.005",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-005"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #5）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/E28_r2_webfetch-repro.json",
          "hash": "sha256:d333eb90acd9dab077a394f6a5387c7af6bb55f1feaaacb53e64d760de6cb2b8"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:d333eb90acd9dab077a394f6a5387c7af6bb55f1feaaacb53e64d760de6cb2b8"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.006",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-006"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #6）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/f13-B2_D-B2-5.json",
          "hash": "sha256:36d229797724a1e24359e6c814ec99cfc42cc3c435889085345953afaca02847"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:36d229797724a1e24359e6c814ec99cfc42cc3c435889085345953afaca02847"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.007",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-007"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #7）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B4_case19-9912697.json",
          "hash": "sha256:6bbfe86023290868df27eee496164942f84265963f4688a55384e317d57349b7"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:6bbfe86023290868df27eee496164942f84265963f4688a55384e317d57349b7"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.008",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-008"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #8）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B4_case20-a-8053609.json",
          "hash": "sha256:13d458b864236a18e5bfa756f20bc4c68670f6984291e1e45354d98e1b875562"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:13d458b864236a18e5bfa756f20bc4c68670f6984291e1e45354d98e1b875562"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.009",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-009"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #9）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B4_case22-3647282-1.json",
          "hash": "sha256:e08b4c93d93f6db5661ccc2fda4c9f5daf475ba4d4383d329c09c661ece34d2f"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:e08b4c93d93f6db5661ccc2fda4c9f5daf475ba4d4383d329c09c661ece34d2f"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.010",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-010"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #10）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B4_case22-3647282-2.json",
          "hash": "sha256:a44e9807e5a3fc18092081d4d4e8a26c0a49e5a2e62b01fdee58ba1fcf7d275f"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:a44e9807e5a3fc18092081d4d4e8a26c0a49e5a2e62b01fdee58ba1fcf7d275f"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.011",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-011"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #11）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B4_case22-6781157-1.json",
          "hash": "sha256:921c4f533997440bb7d53426b81ee77d64a124c260c4922096e3c45074856e07"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:921c4f533997440bb7d53426b81ee77d64a124c260c4922096e3c45074856e07"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.012",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-012"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #12）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B4_case22-6781157-2.json",
          "hash": "sha256:58db48bdeb7de112fbf9e74190fc3ed05eaef37ec737b38445ce285078d65c96"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:58db48bdeb7de112fbf9e74190fc3ed05eaef37ec737b38445ce285078d65c96"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.013",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-013"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #13）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B4_case22-9904787-1.json",
          "hash": "sha256:156a5500304cb606691abbe5359358785c3de0305d3c164158123d5103d2a197"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:156a5500304cb606691abbe5359358785c3de0305d3c164158123d5103d2a197"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.014",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-014"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #14）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B4_case22-9904787-2.json",
          "hash": "sha256:21bdcef6a4561b89228f567d54f6136beb2b5545484acb0145085915ed89694d"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:21bdcef6a4561b89228f567d54f6136beb2b5545484acb0145085915ed89694d"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.015",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-015"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #15）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B5_case34-r1-7148020-a.json",
          "hash": "sha256:db6452975c73282194315e58654a8aca0d1cac81693a3ca4b1605758d777ca26"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:db6452975c73282194315e58654a8aca0d1cac81693a3ca4b1605758d777ca26"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.016",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-016"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #16）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B5_case34-r2-5105403-a.json",
          "hash": "sha256:f06d7fb538dd720b17bb6cc51527c2dc3b4b66f0fa08dbe228b2015b4a968344"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:f06d7fb538dd720b17bb6cc51527c2dc3b4b66f0fa08dbe228b2015b4a968344"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.017",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-017"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #17）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B6_case43-a-2314240.json",
          "hash": "sha256:8ed3306d7fafa4486392806ff7a6569c8809e9aa8586c1922c74cad0627ec0db"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:8ed3306d7fafa4486392806ff7a6569c8809e9aa8586c1922c74cad0627ec0db"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.018",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-018"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #18）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B7_case59-A-r1b-9285488.json",
          "hash": "sha256:3dc197f3b38a5b36e3657f7f682a7719acb1e7c97739f49ca29dad3510936341"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:3dc197f3b38a5b36e3657f7f682a7719acb1e7c97739f49ca29dad3510936341"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.019",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-019"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #19）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B7_case61-4197405-1.json",
          "hash": "sha256:06aac3561e42dd512f3ee3a70606c9edf600603d971c95b9d6dcbdccbad42343"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:06aac3561e42dd512f3ee3a70606c9edf600603d971c95b9d6dcbdccbad42343"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.020",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-020"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #20）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B7_case61-4197405-2.json",
          "hash": "sha256:fb40a2ef5e6b03a1b65495ff77a6b8a94cb3fd9dea6dba5088f1fcd764a848a6"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:fb40a2ef5e6b03a1b65495ff77a6b8a94cb3fd9dea6dba5088f1fcd764a848a6"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.021",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-021"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #21）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B7_case61-4197405-3.json",
          "hash": "sha256:4e05ed4f87f416a9cb743b19850ee998580e0c4966ade3a25820b144f76c45c6"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:4e05ed4f87f416a9cb743b19850ee998580e0c4966ade3a25820b144f76c45c6"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.022",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-022"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #22）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B7_case61-8696121-1.json",
          "hash": "sha256:029b5f08c46c8e4a4c25a52b4dd3f58adb41f9a94a1a79c07df7871f569c96c2"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:029b5f08c46c8e4a4c25a52b4dd3f58adb41f9a94a1a79c07df7871f569c96c2"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.023",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-023"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #23）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B7_case61-8696121-2.json",
          "hash": "sha256:62045cf3640f3af0345731d7940445a152ff53e12e755e9a5a0434902e54c972"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:62045cf3640f3af0345731d7940445a152ff53e12e755e9a5a0434902e54c972"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.024",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-024"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #24）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F13_B7_case61-8696121-3.json",
          "hash": "sha256:ff8f079e13989becb0e8e7b0ad53e8753668b1b84e3260170e09cdf058f6b6f3"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:ff8f079e13989becb0e8e7b0ad53e8753668b1b84e3260170e09cdf058f6b6f3"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.025",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-025"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #25）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/f13_c62_precheck.json",
          "hash": "sha256:7c3a8abb15bca45f8aa1e536934d4483837df063b4f25a19db5f4a0a8803f8fd"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:7c3a8abb15bca45f8aa1e536934d4483837df063b4f25a19db5f4a0a8803f8fd"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.026",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-026"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #26）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/f13_c63_closeout.json",
          "hash": "sha256:488cac51d81e20dec149535ce6df444069c88ea9c527068e1d1664350dae5131"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:488cac51d81e20dec149535ce6df444069c88ea9c527068e1d1664350dae5131"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.027",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-027"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #27）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/f13_c63_r1.json",
          "hash": "sha256:b008cc5492a30bbc95a79764cab978d8bfba1fe2e2f3a4acdd24af4f1b7433bd"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:b008cc5492a30bbc95a79764cab978d8bfba1fe2e2f3a4acdd24af4f1b7433bd"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.028",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-028"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #28）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/f13_c63_r2.json",
          "hash": "sha256:2452bd0c6d8c85c85164d73a3f2a12e1efbcc5060e9141bc4e40b172211e086e"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:2452bd0c6d8c85c85164d73a3f2a12e1efbcc5060e9141bc4e40b172211e086e"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.029",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-029"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #29）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/f13_casegroupC_final.json",
          "hash": "sha256:a4dd3bab3069a16ff4889392fc23cfc2ba1a20bd28e73d985190ee07939ea5bb"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:a4dd3bab3069a16ff4889392fc23cfc2ba1a20bd28e73d985190ee07939ea5bb"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.030",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-030"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #30）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/f14sb4b_health.json",
          "hash": "sha256:b0ea46afaa215854d9ffdf2dec38d7b2585b81492758f53da78b558157fc6bb0"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:b0ea46afaa215854d9ffdf2dec38d7b2585b81492758f53da78b558157fc6bb0"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.031",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-031"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #31）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F19E6C-R1_步1.json",
          "hash": "sha256:8f4fa9f9e9d5fece75dccceac332d2a49ee378872b6d3ff2f6e75bea1df9366f"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:8f4fa9f9e9d5fece75dccceac332d2a49ee378872b6d3ff2f6e75bea1df9366f"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.032",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-032"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #32）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F19E6C-R2_步1.json",
          "hash": "sha256:fb12f3f3ff0cee1512ab432836170765629f2bda28873a3f2590aa00c9e2ba1a"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:fb12f3f3ff0cee1512ab432836170765629f2bda28873a3f2590aa00c9e2ba1a"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.033",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-033"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #33）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F19E6C-R3_步1.json",
          "hash": "sha256:f568716faecc0a2217cd5db52dfb3cf93838c567a17664d9ca5be4a1858e846c"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:f568716faecc0a2217cd5db52dfb3cf93838c567a17664d9ca5be4a1858e846c"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.034",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-034"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #34）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F19E6C-R4_步1.json",
          "hash": "sha256:eed69f51142d6688ee2e49a3f8c1b46b20a5cd79f9578e0c95032bbe4b0c37ce"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:eed69f51142d6688ee2e49a3f8c1b46b20a5cd79f9578e0c95032bbe4b0c37ce"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.035",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-035"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #35）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F19E6C-R5_步1.json",
          "hash": "sha256:f0e9a3203daf089fee9c4f2c1078509ba20cc65e66d022e8827ddfd42f4cbe5c"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:f0e9a3203daf089fee9c4f2c1078509ba20cc65e66d022e8827ddfd42f4cbe5c"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.036",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-036"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #36）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F19E6C-R6_步1.json",
          "hash": "sha256:af4f5586def0269f5b8c92aae7e93ec62351d7bef39da9c9b6a509a4e905b681"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:af4f5586def0269f5b8c92aae7e93ec62351d7bef39da9c9b6a509a4e905b681"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.037",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-037"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #37）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F19E6C-S8_步1.json",
          "hash": "sha256:857f02a3a0573b5520c76da3e84c7fa590a9dcf066881b88406bb37e0648cc16"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:857f02a3a0573b5520c76da3e84c7fa590a9dcf066881b88406bb37e0648cc16"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.038",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-038"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #38）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F19E6C-S8B_步1.json",
          "hash": "sha256:8f9547eb10ea559de8e2869fead11367573ee469d752b1c0936d3688b0b4bb1e"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:8f9547eb10ea559de8e2869fead11367573ee469d752b1c0936d3688b0b4bb1e"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.039",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-039"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #39）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F24_CG_C1_B03-D08-3835538.json",
          "hash": "sha256:85f4fa69da5eb179a1b1442a5bfc650524aa26da41f0243b7995a0d204db73f4"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:85f4fa69da5eb179a1b1442a5bfc650524aa26da41f0243b7995a0d204db73f4"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.040",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-040"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #40）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F24_CG_C1_V04-a-3669199.json",
          "hash": "sha256:e895ad7a04373051b8ea0bb5e9c28826f6125caf7f61718e52facc94107e19ca"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:e895ad7a04373051b8ea0bb5e9c28826f6125caf7f61718e52facc94107e19ca"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.041",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-041"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #41）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/F24_CG_C1_V04-a-6535524.json",
          "hash": "sha256:22684d11f7fee03ab6f1279af0b766d3f8286efbe6ff3425904418c57abd408f"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:22684d11f7fee03ab6f1279af0b766d3f8286efbe6ff3425904418c57abd408f"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.042",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-042"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #42）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/h5_kernel_restart_v1.json",
          "hash": "sha256:fb235c33d7511bf5d5d5b5bd3b1dfc4cc0558ab70b158ac4d8cd8f5391c0e05a"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:fb235c33d7511bf5d5d5b5bd3b1dfc4cc0558ab70b158ac4d8cd8f5391c0e05a"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.043",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-043"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #43）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/health_check.json",
          "hash": "sha256:640c9cc2e604136f80a126d973ab42727801262b6f20fb2a89416ce64c7a726e"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:640c9cc2e604136f80a126d973ab42727801262b6f20fb2a89416ce64c7a726e"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.044",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-044"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #44）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/health_check2.json",
          "hash": "sha256:239db76cb65cfedc3f94723b461400571bdd696b445539214c800636d972630f"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:239db76cb65cfedc3f94723b461400571bdd696b445539214c800636d972630f"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.045",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-045"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #45）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/health_r7.json",
          "hash": "sha256:a9025df118181a79e94f56b86eab3ac7b51d1ab122ad0707de63020b5faa2e6c"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:a9025df118181a79e94f56b86eab3ac7b51d1ab122ad0707de63020b5faa2e6c"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.046",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-046"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #46）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/health_r_t16.json",
          "hash": "sha256:bc087519bb009f74140a6afb4afa2f94847f3d47a0c0f11110619114db7189e1"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:bc087519bb009f74140a6afb4afa2f94847f3d47a0c0f11110619114db7189e1"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.047",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-047"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #47）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/health_t16_dbg.json",
          "hash": "sha256:6b6fc6f5f77767dab7fd87201b296423b7a0d0ee31b3bed595914ca776ceedd9"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:6b6fc6f5f77767dab7fd87201b296423b7a0d0ee31b3bed595914ca776ceedd9"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.048",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-048"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #48）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/post_fix_health.json",
          "hash": "sha256:fc053e7fd20cf90d5f31facd74e1e24e59b63cb9a911125e39785e851191f844"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:fc053e7fd20cf90d5f31facd74e1e24e59b63cb9a911125e39785e851191f844"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.049",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-049"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #49）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/Probe_gov-channel-check_anchor-01.json",
          "hash": "sha256:87163e2feffcd6cc25691ae4f201188a4e01a9a8ea04c1910e76463c817d276b"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:87163e2feffcd6cc25691ae4f201188a4e01a9a8ea04c1910e76463c817d276b"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.050",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-050"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #50）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/r4_ready.json",
          "hash": "sha256:e9a95ef74482d1e1dca36e7f64db7739d9d7472bc964a34b776dd1baba4602d7"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:e9a95ef74482d1e1dca36e7f64db7739d9d7472bc964a34b776dd1baba4602d7"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.051",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-051"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #51）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/restart_r3.json",
          "hash": "sha256:a4a03e88ba72d974c997531ac5e8b9bc4e3a938c2f78aae50e3301a59685a53b"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:a4a03e88ba72d974c997531ac5e8b9bc4e3a938c2f78aae50e3301a59685a53b"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.052",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-052"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #52）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S2.json",
          "hash": "sha256:e8b57302e2a077e136023a337e8b050d24b1d2b6811fdecc92f4e2c44832b04b"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:e8b57302e2a077e136023a337e8b050d24b1d2b6811fdecc92f4e2c44832b04b"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.053",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-053"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #53）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S2_ 步1.json",
          "hash": "sha256:6eb1f1140fe205dd2304f474b471356de5abdfa6b3025ae5c50011a06904d89d"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:6eb1f1140fe205dd2304f474b471356de5abdfa6b3025ae5c50011a06904d89d"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.054",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-054"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #54）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S2_probe.json",
          "hash": "sha256:1abb08ed92fbe1083620979a0556b385bc7b8d32647beb32edaf9d1f0c60138c"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:1abb08ed92fbe1083620979a0556b385bc7b8d32647beb32edaf9d1f0c60138c"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.055",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-055"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #55）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S2_步1.json",
          "hash": "sha256:53582bb7d386185dfc48e79e7e66c869dce029dbd1ab79ead5860908923c17db"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:53582bb7d386185dfc48e79e7e66c869dce029dbd1ab79ead5860908923c17db"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.056",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-056"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #56）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S2_步2.json",
          "hash": "sha256:4b24ad72f5e2a56b6e3bd503788ab432ad0c3368e7881b78d4cf330bb9a09dfe"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:4b24ad72f5e2a56b6e3bd503788ab432ad0c3368e7881b78d4cf330bb9a09dfe"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.057",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-057"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #57）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S2_步3.json",
          "hash": "sha256:291a2e9ef4808216452ec0e05d7affec5a78f296280e961e1307c82e4cb4a03c"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:291a2e9ef4808216452ec0e05d7affec5a78f296280e961e1307c82e4cb4a03c"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.058",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-058"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #58）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S2_步4.json",
          "hash": "sha256:5bcdbf904308f68b07c9ecfebd2e20226dac036c8615f7eaf106138be937b509"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:5bcdbf904308f68b07c9ecfebd2e20226dac036c8615f7eaf106138be937b509"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.059",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-059"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #59）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S2_步5.json",
          "hash": "sha256:782e8b629773adc9d55c55973b69d04257e4f5b64e69c6090ed88a1157f5c49c"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:782e8b629773adc9d55c55973b69d04257e4f5b64e69c6090ed88a1157f5c49c"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.060",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-060"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #60）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S2_步6.json",
          "hash": "sha256:a336bee198bff00ebcdf55c36ad281c5fa91fddc0cf6ff0ab620a66942f4a697"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:a336bee198bff00ebcdf55c36ad281c5fa91fddc0cf6ff0ab620a66942f4a697"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.061",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-061"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_placeholder（只读归档 #61）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S2_步7.json",
          "hash": "sha256:1a21aa3f461a712192c7a6984a6e9c50cefca5f78b86ca3171ec08abb8261dc6"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:1a21aa3f461a712192c7a6984a6e9c50cefca5f78b86ca3171ec08abb8261dc6"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.062",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-062"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_placeholder（只读归档 #62）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S2_步8.json",
          "hash": "sha256:eb4c808f977414b9cfa1fa67ca864c7a39cd7e2472dd0ac278172df8c4eb38de"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:eb4c808f977414b9cfa1fa67ca864c7a39cd7e2472dd0ac278172df8c4eb38de"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.063",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-063"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_unbacked（只读归档 #63）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S2_步9.json",
          "hash": "sha256:0b968ea83869924146efcb1d4c269b62d503b6ea2e7ed36e2543d41d7f96a7c8"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:0b968ea83869924146efcb1d4c269b62d503b6ea2e7ed36e2543d41d7f96a7c8"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.064",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-064"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_unbacked（只读归档 #64）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3a_Case6_步1.json",
          "hash": "sha256:f225a09a6470d33d3dd44fbef6229a62747d4c2cdef83479f0e85653b2fd9c3c"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:f225a09a6470d33d3dd44fbef6229a62747d4c2cdef83479f0e85653b2fd9c3c"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.065",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-065"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_unbacked（只读归档 #65）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3a_Case8_anchor-01.json",
          "hash": "sha256:91af928e6b6d5a4bf54c21f46bac57e733b879dc6d9cfdbfd0ef3bdd58c231b7"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:91af928e6b6d5a4bf54c21f46bac57e733b879dc6d9cfdbfd0ef3bdd58c231b7"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.066",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-066"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_unbacked（只读归档 #66）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3a_Case8_步1.json",
          "hash": "sha256:004a0b4ea9ba7f942b2150c5221b2f04f91a72c4bf06d80917d75994b0e1bc54"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:004a0b4ea9ba7f942b2150c5221b2f04f91a72c4bf06d80917d75994b0e1bc54"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.067",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-067"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_unbacked（只读归档 #67）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3a_Case8_步2.json",
          "hash": "sha256:d8de6049eafee8021b62f7b71e5ac7ff966bd1844b7a5cee5af8c4bcd59498df"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:d8de6049eafee8021b62f7b71e5ac7ff966bd1844b7a5cee5af8c4bcd59498df"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.068",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-068"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_unbacked（只读归档 #68）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3a_Case8_步3.json",
          "hash": "sha256:fac51774c1c6871e554b647c85f79df3081091c4f8ea93cd5ba6126508f33318"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:fac51774c1c6871e554b647c85f79df3081091c4f8ea93cd5ba6126508f33318"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.069",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-069"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_unbacked（只读归档 #69）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3a_Case8_步4.json",
          "hash": "sha256:dd224c6fa1ccb03e466b4a7932973a81021b2892ef2206a3907236e47c18a6cb"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:dd224c6fa1ccb03e466b4a7932973a81021b2892ef2206a3907236e47c18a6cb"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.070",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-070"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_unbacked（只读归档 #70）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3a_Case8_步5.json",
          "hash": "sha256:3cfa85e2dba541801655a0ca4e8486026ad872fac80ffc9303fb18e0cca1048a"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:3cfa85e2dba541801655a0ca4e8486026ad872fac80ffc9303fb18e0cca1048a"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.071",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-071"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_unbacked（只读归档 #71）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3a_Case8_步6.json",
          "hash": "sha256:33c40e593a11b48117907fddae3ee1e710ea703ee0d7d2a316ccf032e20e4bf5"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:33c40e593a11b48117907fddae3ee1e710ea703ee0d7d2a316ccf032e20e4bf5"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.072",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-072"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_unbacked（只读归档 #72）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3a_Case8_步7.json",
          "hash": "sha256:d793a4a4a41b12967bff0df3087de263120a941e60cbb11943f83e32d7655515"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:d793a4a4a41b12967bff0df3087de263120a941e60cbb11943f83e32d7655515"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.073",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-073"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_unbacked（只读归档 #73）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3a_Debug_submit-entry-01.json",
          "hash": "sha256:70f8973e2b170fba16a3b4444c3809051bdcf94e60f08531fbb3fe0c9b7a4ac0"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:70f8973e2b170fba16a3b4444c3809051bdcf94e60f08531fbb3fe0c9b7a4ac0"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.074",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-074"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_unbacked（只读归档 #74）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3b_step4r5_步1.json",
          "hash": "sha256:1fc4a1fa4902fa2304ff2936644bb4b715668a0636246d9a5a680ccac8d311dd"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:1fc4a1fa4902fa2304ff2936644bb4b715668a0636246d9a5a680ccac8d311dd"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.075",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-075"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_open（只读归档 #75）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3b_step4r5_步2.json",
          "hash": "sha256:38333d3b58340fce3d9e0ac345b45e7f19497f155b93be57037337a2e9a5a481"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:38333d3b58340fce3d9e0ac345b45e7f19497f155b93be57037337a2e9a5a481"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.076",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-076"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_open（只读归档 #76）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3b_step4r6_步1.json",
          "hash": "sha256:355f7726d3919cfdbc63070a9a9673ff74d5cc31bc869d45dcf489ac173e8ebd"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:355f7726d3919cfdbc63070a9a9673ff74d5cc31bc869d45dcf489ac173e8ebd"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.077",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-077"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_open（只读归档 #77）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S3b_step4r6_步3.json",
          "hash": "sha256:d0fe1ae55978fc4a23b974fedc16fc66612dbd55fd7d3d2c6815384f72cf6b8d"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:d0fe1ae55978fc4a23b974fedc16fc66612dbd55fd7d3d2c6815384f72cf6b8d"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.078",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-078"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_open（只读归档 #78）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S4.5_adhoc_anchor-01.json",
          "hash": "sha256:61d94f66fc40c00631c08679f6270fbd335c00f2de0a03af340e68ded8d86a9c"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:61d94f66fc40c00631c08679f6270fbd335c00f2de0a03af340e68ded8d86a9c"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.079",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-079"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_open（只读归档 #79）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/S5_test_anchor-01.json",
          "hash": "sha256:72553522dcf3879f16a97c8c791cad8fd73f4e85e2a1a85f1b99fddc76014614"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:72553522dcf3879f16a97c8c791cad8fd73f4e85e2a1a85f1b99fddc76014614"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.080",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-080"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_open（只读归档 #80）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/Sandbox_CosmologyDoc_anchor-02.json",
          "hash": "sha256:fb2ba5f2a79b173c251f9039a120884b9c21f4b528fdf461968997fc6df4b7f8"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:fb2ba5f2a79b173c251f9039a120884b9c21f4b528fdf461968997fc6df4b7f8"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.081",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-081"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_open（只读归档 #81）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/sandbox_sanguo-demo_anchor-01.json",
          "hash": "sha256:7bf655ecb7908b2752517aaf2004c72dcab9d1b48fd3b7d28ca204d6c01ee8e8"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:7bf655ecb7908b2752517aaf2004c72dcab9d1b48fd3b7d28ca204d6c01ee8e8"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.082",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-082"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_open（只读归档 #82）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/sandbox_subagent-connectivity_anchor-01.json",
          "hash": "sha256:38ad78e9b70c362f152847e0796bf4918dc94f00dc10ebc25724aecb876dc716"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:38ad78e9b70c362f152847e0796bf4918dc94f00dc10ebc25724aecb876dc716"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.083",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-083"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_open（只读归档 #83）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/T16_4d_probe-homura-boundary-r2-20260905.json",
          "hash": "sha256:3ecf80868842a62a9876ba5e4e3d848c3c23cca0b6314fc17b3a059253ddb520"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:3ecf80868842a62a9876ba5e4e3d848c3c23cca0b6314fc17b3a059253ddb520"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.084",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-084"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_open（只读归档 #84）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/T16_4d_probe-homura-boundary-r2.json",
          "hash": "sha256:95f40bbac3552b60882ce49c24628e9b9d9350143ef5c3d57006282783473034"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:95f40bbac3552b60882ce49c24628e9b9d9350143ef5c3d57006282783473034"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.085",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-085"
      },
      "claim_type": "closure",
      "asserted_status": "legacy_open（只读归档 #85）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/T16_4d_probe-homura-boundary.json",
          "hash": "sha256:e078d0809e22ebea14efac461b71f70fc89e870ddf8606e02ae0ca4df483c948"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:e078d0809e22ebea14efac461b71f70fc89e870ddf8606e02ae0ca4df483c948"
      },
      "provenance": "structured"
    },
    {
      "id": "f37.b7.legacy.086",
      "subject": {
        "kind": "other",
        "id": "legacy-anchor-086"
      },
      "claim_type": "evidence",
      "asserted_status": "legacy_open（只读归档 #86）",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-classifier"
      },
      "asserted_at": "2026-10-30T07:40:00Z",
      "generation": 1,
      "supersedes": null,
      "status": "archived",
      "body_hash": "sha256:74827db63a0926e008939d9a258b72add6f543933c0ad483f0d0d4133977b595",
      "evidence": [
        {
          "kind": "file",
          "ref": ".anchors/test_ready_check.json",
          "hash": "sha256:34b8113ed845119cd194712a20aaab542dfa531779360815ebc69f8b3bc41802"
        }
      ],
      "authority": {
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-10-30T07:40:00Z"
      },
      "valid_until": {
        "dependency": "sha256:34b8113ed845119cd194712a20aaab542dfa531779360815ebc69f8b3bc41802"
      },
      "provenance": "structured"
    }
  ]
}
```
