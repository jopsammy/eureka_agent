# 任务锚点：f10-website-progress-tree
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f10-website-progress-tree",
      "subject": {
        "kind": "task",
        "id": "f10-website-progress-tree"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合（2026-09-20 人类裁决：F10 支线项目内闭合；施工侧验收通过 + 本仓零运行时改动）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g2"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:5d0e02b9b2ed03170fbb1dd80450f5cbc2cb1e976e7d837a06fc1f3705b1d56f",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f10-website-progress-tree/spec.md",
          "hash": "sha256:90a0a0603e12c2e77d5f0532f3288a7c82ef14776668a71c62cea2c9a402d88f"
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
        "dependency": "sha256:90a0a0603e12c2e77d5f0532f3288a7c82ef14776668a71c62cea2c9a402d88f"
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

- **task 标题**：# f10 工程进展树页面 —— 立项（spec）
- **来源目录**：`.trae/specs/f10-website-progress-tree`（只读）
- **映射来源**：`test_reports/f37/hsg/h14/a/inventory.json`、`test_reports/f37/hsg/h14/b/classification.json`
- **生成器**：`h14c-gen/v1`

## 一、本文件是什么（性质与边界）

- 这是**真实 task 锚点**的文档化映射，不是 legacy 86 归档，也不是合成样张。
- `asserted_status` 抄录 H-14a 的 `status_raw.value` 原文；`authority` 只认原四锚文档中显式的人类批准或 GN-004 结论。
- 本文件**不重新裁定** task 闭合，不把「任务已闭合」自动升格为人类权威，不把 GN-004 单侧结论写成 `human`。
- `status=closed` 是 claim **生命周期**（由 H-14a `status_bucket_derived=closed` 映射：closed/terminal-dispatch→closed，open/partial→declared，not-started→unverified），**语义状态**见 §三原文引用。

## 二、四锚与证据索引

| 锚 | 存在 | 路径 |
|---|---|---|
| `spec.md` | 是 | `.trae/specs/f10-website-progress-tree/spec.md` |
| `topology.md` | 否 | `.trae/specs/f10-website-progress-tree/topology.md` |
| `tasks.md` | 否 | `.trae/specs/f10-website-progress-tree/tasks.md` |
| `checklist.md` | 否 | `.trae/specs/f10-website-progress-tree/checklist.md` |
| `note.md` | 否 | `.trae/specs/f10-website-progress-tree/note.md` |
| `ledger/` | 否 | `.trae/specs/f10-website-progress-tree/ledger/` |

- 已存在：spec.md
- 缺失：topology.md、tasks.md、checklist.md、note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f10-website-progress-tree/spec.md`（kind=`file`）— `sha256:90a0a0603e12c2e77d5f0532f3288a7c82ef14776668a71c62cea2c9a402d88f`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f10-website-progress-tree/spec.md:4`）：

  > 已闭合（2026-09-20 人类裁决：F10 支线项目内闭合；施工侧验收通过 + 本仓零运行时改动）

- **权威原文**（`.trae/specs/f10-website-progress-tree/spec.md:83`）：

  > 2026-09-20 人类裁决「F10 支线闭合，本项目内闭合」

- **权威归类**：H-14a `authority_raw=human` → 本 claim `authority.kind=human`、`authority.actor=human`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "遗留挂账（不阻塞闭合）：站点侧推送未批准（推送前待办四项）", "evidence": ".trae/specs/f10-website-progress-tree/spec.md:84"}

**H-14b 分类登记的条件 / 残余**

- 仅 spec 立项登记件，非完整三件套

**H-14a 登记的闭合证据**

- 施工仓页面 1.2.0-structure 落地（119 节点 / 21 墙），全链验收 E2E-17 34/34 + 机校 27/27 + 构建零错 + GN-004 CAUTION-PASS，五张目视截图人类整体批准 — `.trae/specs/f10-website-progress-tree/spec.md:81`；119 节点 / 21 墙 / 34/34 / 27/27 / CAUTION-PASS
- 本仓闭合判据「本仓未被改动」成立（仅立项与状态留痕） — `.trae/specs/f10-website-progress-tree/spec.md:83`；零运行时改动

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f10-website-progress-tree/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f10-website-progress-tree.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- 无（H-14a 未找到明确相关文档）

## 六、声明块（全文唯一，置于文档顶部）

