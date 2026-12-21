# 任务锚点：s3b-independent-review
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.s3b-independent-review",
      "subject": {
        "kind": "task",
        "id": "s3b-independent-review"
      },
      "claim_type": "closure",
      "asserted_status": "2026-08-31 v4：冻结，残余吸收进 S4.5",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g1"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:d50586fa0d1ce0453db00a004a011dfb4b9e107564dfff201c9941529b146509",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/s3b-independent-review/spec.md",
          "hash": "sha256:4df7da1725b0680569e0dd7d11c2be66dbe993ec00a7cfa018c241785dd597f4"
        },
        {
          "kind": "report",
          "ref": "test_reports/f37/hsg/h14/a/inventory.json",
          "hash": "sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3"
        },
        {
          "kind": "report",
          "ref": "test_reports/f37/hsg/h14/b/classification.json",
          "hash": "sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0"
        },
        {
          "kind": "report",
          "ref": "test_reports/f37/drift/migration/MIGRATION_RECORD.json",
          "hash": "sha256:f655179dcabb53ebf623d85b56eecf464e6c152ee7b52dab2804a73458c87013"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "human",
        "decided_at": "2026-11-01T19:20:00+08:00"
      },
      "valid_until": {
        "dependency": "sha256:4df7da1725b0680569e0dd7d11c2be66dbe993ec00a7cfa018c241785dd597f4"
      },
      "provenance": "declared",
      "relations": []
    }
  ]
}
```

> **状态锚点 / 任务闭合与状态** · `claim_type=closure` · scope=`f37/homura-s-gun` · `status=closed`
>
> 本文件由 **H-14c** 从真实 `.trae` task 四锚与证据**映射**生成（staging，位于 `test_reports/f37/hsg/h14/documents/`）。机器可读声明只存在于顶部唯一的 `anchor-header` 块中；正文仅供人类阅读，不参与声明语义。

- **task 标题**：S3b「审得出」（GN-004 审查机制拉通）——施工 spec
- **来源目录**：`.trae/specs/s3b-independent-review`（只读）
- **映射来源**：`test_reports/f37/hsg/h14/a/inventory.json`、`test_reports/f37/hsg/h14/b/classification.json`
- **生成器**：`h14c-gen/v1`

## 一、本文件是什么（性质与边界）

- 这是**真实 task 锚点**的文档化映射，不是 legacy 86 归档，也不是合成样张。
- `asserted_status` 抄录 H-14a 的 `status_raw.value` 原文；`authority` 只认原四锚文档中显式的人类批准或 GN-004 结论。
- 本文件**不重新裁定** task 闭合，不把「任务已闭合」自动升格为人类权威，不把 GN-004 单侧结论写成 `human`。
- `status=closed` 是 claim **生命周期**（由 H-14a `status_bucket_derived=terminal-dispatch` 映射：closed/terminal-dispatch→closed，open/partial→declared，not-started→unverified），**语义状态**见 §三原文引用。

## 二、四锚与证据索引

| 锚 | 存在 | 路径 |
|---|---|---|
| `spec.md` | 是 | `.trae/specs/s3b-independent-review/spec.md` |
| `topology.md` | 否 | `.trae/specs/s3b-independent-review/topology.md` |
| `tasks.md` | 是 | `.trae/specs/s3b-independent-review/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/s3b-independent-review/checklist.md` |
| `note.md` | 否 | `.trae/specs/s3b-independent-review/note.md` |
| `ledger/` | 否 | `.trae/specs/s3b-independent-review/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md
- 缺失：topology.md、note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/s3b-independent-review/spec.md`（kind=`file`）— `sha256:4df7da1725b0680569e0dd7d11c2be66dbe993ec00a7cfa018c241785dd597f4`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/s3b-independent-review/spec.md:19`）：

  > 2026-08-31 v4：冻结，残余吸收进 S4.5

- **权威原文**（`.trae/specs/s3b-independent-review/spec.md:10`）：

  > 人类裁定 S4.5「统一闭合」立项——本阶段 Task 7 残余（④-c/④-d 权限探针 + 7.2 红线核对）吸收进 S4.5

- **权威归类**：H-14a `authority_raw=human` → 本 claim `authority.kind=human`、`authority.actor=human`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "残余 7.2 红线核对并入 S4.5 T16（④-c/④-d 已于 2026-09-04/05 通过，见 checklist.md:54-55）", "evidence": ".trae/specs/s3b-independent-review/checklist.md:4"}

**H-14b 分类登记的条件 / 残余**

- terminal-dispatch: 冻结/残余吸收进 S4.5

**H-14a 登记的闭合证据**

- 人类闭合审查 5 步通过的权威证据在 checklist §七 — `.trae/specs/s3b-independent-review/checklist.md:4`；残余（④-c/④-d 并入 + 7.2 红线核对）由 S4.5 T16 承接
- U1 双通道机械验证 PASS — `.trae/specs/s3b-independent-review/checklist.md:56`；x6-r2；submission_id=gn004-sandbox-x-20260824-001；U1 7 条记录
- S3b 闭合由 S4.5 闭合等价承接 — `.trae/specs/s3b-independent-review/spec.md:10`；2026-08-31 人类裁决

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/s3b-independent-review/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/s3b-independent-review.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）
- `terminal_dispatch`：终态处置（冻结 / 吸收 / 冷藏），生命周期记为 `closed`；处置关系以四锚原文为准，不在此新建边。

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20260821_模块0_S3b调度接线.md`
- `.trae/documents/20260821_模块0_S3b结论回传召回双通道.md`
- `.trae/documents/20260821_模块5_S3b阶段集成验证.md`
- `.trae/documents/20260824_模块0_S3b可见性三缺口修复.md`

## 六、声明块（全文唯一，置于文档顶部）

