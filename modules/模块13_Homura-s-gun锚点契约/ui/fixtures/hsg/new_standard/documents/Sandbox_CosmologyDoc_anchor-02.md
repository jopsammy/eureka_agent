# 锚点文档：Sandbox:CosmologyDoc:anchor-02
```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "f37/b7",
  "claims": [
    {
      "id": "legacy.Sandbox:CosmologyDoc:anchor-02",
      "subject": {
        "kind": "artifact",
        "id": "Sandbox:CosmologyDoc:anchor-02"
      },
      "claim_type": "closure",
      "asserted_status": "未闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "legacy-import"
      },
      "asserted_at": "2026-10-30T09:40:27+08:00",
      "generation": 2,
      "supersedes": "legacy.Sandbox:CosmologyDoc:anchor-02",
      "status": "archived",
      "body_hash": "sha256:310453ee5d409127769943d74d6cc6766c87c646a6b61fe7355426eec52e805a",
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
        "decided_at": "2026-10-30T09:40:27+08:00"
      },
      "valid_until": {
        "dependency": "sha256:fb2ba5f2a79b173c251f9039a120884b9c21f4b528fdf461968997fc6df4b7f8"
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
| claim id | `legacy.Sandbox:CosmologyDoc:anchor-02` |
| subject | `artifact:Sandbox:CosmologyDoc:anchor-02` |
| 声明类型 claim_type | `closure` |
| 断言状态 asserted_status | `未闭合` |
| 生命周期 status | `archived` |
| 锚点族 family | `state`（状态锚点 / 闭合声明） |
| 权威 authority | `none`（actor=`none`，decided_at=`2026-10-30T09:40:27+08:00`） |
| 证据 evidence | `.anchors/Sandbox_CosmologyDoc_anchor-02.json`（`sha256:fb2ba5f2a79b173c251f9039a120884b9c21f4b528fdf461968997fc6df4b7f8`） |
| 来源 source_file | `.anchors/Sandbox_CosmologyDoc_anchor-02.json` |
| legacy bucket | `legacy_open` |
| 批次 batch_id | `legacy-import-20261030T094027+0800` |
| generation / supersedes | `1` / `null` |
| provenance | `structured` |
| 文档路径 document_ref | `test_reports/f37/hsg/new_standard/documents/Sandbox_CosmologyDoc_anchor-02.md` |
| 归档文档 archive_document_ref | `.trae/documents/archive/anchors/legacy/Sandbox_CosmologyDoc_anchor-02.md`（待主线程验收后复制） |


## 声明说明

该声明的主体是 `artifact:Sandbox:CosmologyDoc:anchor-02`，声明类型为 `closure`（闭合声明）。历史断言给出 `未闭合`。

这是一条**归档**声明（`status=archived`），不是活跃闭合结论：`authority.kind=none` 表示从未获得人类或 GN-004 的权威认证，`provenance=structured` 表示声明由结构化迁移产生而非人工签收。本条永不产生 `SUPPORTED`。

`asserted_by` 为 `agent:legacy-import`，断言时间 `2026-10-30T09:40:27+08:00`；`generation=1`，`supersedes=null`，即本代声明不取代任何先前声明。

## 证据与出处

证据来源文件：`.anchors/Sandbox_CosmologyDoc_anchor-02.json`（kind=`file`），其真实字节 sha256 为 `sha256:fb2ba5f2a79b173c251f9039a120884b9c21f4b528fdf461968997fc6df4b7f8`。`source_file` 即 `.anchors/Sandbox_CosmologyDoc_anchor-02.json`，与证据引用一致。

`valid_until.dependency` 复用该证据哈希：`sha256:fb2ba5f2a79b173c251f9039a120884b9c21f4b528fdf461968997fc6df4b7f8`。证据文件位于只读归档面 `.anchors/`，本次迁移未改动其字节。

## 迁移注记

本文件由 legacy 86 条归档声明逐条拆分而来（批次 `legacy-import-20261030T094027+0800`，断言时间 `2026-10-30T09:40:27+08:00`）。旧分类桶 `legacy_open` 只作 provenance：开放型历史锚点（历史断言仍未闭合）。

关系：`part_of=f37/b7::closure`；`evidenced_by=.anchors/Sandbox_CosmologyDoc_anchor-02.json`；`document_ref=test_reports/f37/hsg/new_standard/documents/Sandbox_CosmologyDoc_anchor-02.md`；`generation=1`；`supersedes=null`；`causal_edges=[]`（no supersedes; one batch; no causal evidence in current data）。不编造因果边。

本文件写入 test_reports/f37/hsg/new_standard/documents/Sandbox_CosmologyDoc_anchor-02.md；其归档副本应位于 `.trae/documents/archive/anchors/legacy/Sandbox_CosmologyDoc_anchor-02.md`，由主线程验收后复制，本次未直接写入归档目录。
