# 锚点文档：r4_ready
```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "f37/b7",
  "claims": [
    {
      "id": "legacy.r4_ready",
      "subject": {
        "kind": "artifact",
        "id": "r4_ready"
      },
      "claim_type": "closure",
      "asserted_status": "当前不可判定",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-import"
      },
      "asserted_at": "2026-10-30T09:40:27+08:00",
      "generation": 2,
      "supersedes": "legacy.r4_ready",
      "status": "archived",
      "body_hash": "sha256:6b3ef6966a0e769c4a06984aee4a8c460e287c0598f42505b2cd5bbbc6eaf7db",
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
        "decided_at": "2026-10-30T09:40:27+08:00"
      },
      "valid_until": {
        "dependency": "sha256:e9a95ef74482d1e1dca36e7f64db7739d9d7472bc964a34b776dd1baba4602d7"
      },
      "provenance": "structured"
    }
  ]
}
```

> **状态锚点 / 闭合声明（family=state）** · 归档档案（status=archived） · scope=`f37/b7`
>
> 本文件是**单一锚点**的独立声明文档。机器可读声明只存在于顶部唯一的 `anchor-header` 块中，系统从该块抽取声明；本正文仅供人类阅读，不参与声明语义。

## 元信息

| 项 | 值 |
|---|---|
| claim id | `legacy.r4_ready` |
| subject | `artifact:r4_ready` |
| 声明类型 claim_type | `closure` |
| 断言状态 asserted_status | `当前不可判定` |
| 生命周期 status | `archived` |
| 锚点族 family | `state`（状态锚点 / 闭合声明） |
| 权威 authority | `none`（actor=`none`，decided_at=`2026-10-30T09:40:27+08:00`） |
| 证据 evidence | `.anchors/r4_ready.json`（`sha256:e9a95ef74482d1e1dca36e7f64db7739d9d7472bc964a34b776dd1baba4602d7`） |
| 来源 source_file | `.anchors/r4_ready.json` |
| legacy bucket | `legacy_placeholder` |
| 批次 batch_id | `legacy-import-20261030T094027+0800` |
| generation / supersedes | `1` / `null` |
| provenance | `structured` |
| 文档路径 document_ref | `test_reports/f37/hsg/new_standard/documents/r4_ready.md` |
| 归档文档 archive_document_ref | `.trae/documents/archive/anchors/legacy/r4_ready.md`（待主线程验收后复制） |


## 声明说明

该声明的主体是 `artifact:r4_ready`，声明类型为 `closure`（闭合声明）。历史断言给出 `当前不可判定`。

这是一条**归档**声明（`status=archived`），不是活跃闭合结论：`authority.kind=none` 表示从未获得人类或 GN-004 的权威认证，`provenance=structured` 表示声明由结构化迁移产生而非人工签收。本条永不产生 `SUPPORTED`。

`asserted_by` 为 `agent:legacy-import`，断言时间 `2026-10-30T09:40:27+08:00`；`generation=1`，`supersedes=null`，即本代声明不取代任何先前声明。

## 证据与出处

证据来源文件：`.anchors/r4_ready.json`（kind=`file`），其真实字节 sha256 为 `sha256:e9a95ef74482d1e1dca36e7f64db7739d9d7472bc964a34b776dd1baba4602d7`。`source_file` 即 `.anchors/r4_ready.json`，与证据引用一致。

`valid_until.dependency` 复用该证据哈希：`sha256:e9a95ef74482d1e1dca36e7f64db7739d9d7472bc964a34b776dd1baba4602d7`。证据文件位于只读归档面 `.anchors/`，本次迁移未改动其字节。

## 迁移注记

本文件由 legacy 86 条归档声明逐条拆分而来（批次 `legacy-import-20261030T094027+0800`，断言时间 `2026-10-30T09:40:27+08:00`）。旧分类桶 `legacy_placeholder` 只作 provenance：占位型历史锚点（结构化占位，历史未提供实质证据内容）。

关系：`part_of=f37/b7::closure`；`evidenced_by=.anchors/r4_ready.json`；`document_ref=test_reports/f37/hsg/new_standard/documents/r4_ready.md`；`generation=1`；`supersedes=null`；`causal_edges=[]`（no supersedes; one batch; no causal evidence in current data）。不编造因果边。

本文件写入 test_reports/f37/hsg/new_standard/documents/r4_ready.md；其归档副本应位于 `.trae/documents/archive/anchors/legacy/r4_ready.md`，由主线程验收后复制，本次未直接写入归档目录。
