# 任务锚点：f35-ux-soundscape
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f35-ux-soundscape",
      "subject": {
        "kind": "task",
        "id": "f35-ux-soundscape"
      },
      "claim_type": "evidence",
      "asserted_status": "三值总标：未闭合（设计面已闭合；验证面未闭合；裁决面未裁）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g4"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:6f88dcf3700dcff8da7523a4e000f8519940d25665d54fb1d3ac4c4be5d2c3d6",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f35-ux-soundscape/note.md",
          "hash": "sha256:7ae3240828299679a20a2da04d1ecf243ff1e1ac68a7492b10a9ef5996d12b49"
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
        "kind": "none",
        "actor": "none",
        "decided_at": "2026-11-01T19:20:00+08:00"
      },
      "valid_until": {
        "dependency": "sha256:7ae3240828299679a20a2da04d1ecf243ff1e1ac68a7492b10a9ef5996d12b49"
      },
      "provenance": "declared",
      "relations": []
    }
  ]
}
```

> **状态锚点 / 任务闭合与状态** · `claim_type=evidence` · scope=`f37/homura-s-gun` · `status=declared`
>
> 本文件由 **H-14c** 从真实 `.trae` task 四锚与证据**映射**生成（staging，位于 `test_reports/f37/hsg/h14/documents/`）。机器可读声明只存在于顶部唯一的 `anchor-header` 块中；正文仅供人类阅读，不参与声明语义。

- **task 标题**：# f35 · 关键行为音效系统（反馈音景）· 定形面（spec.md）
- **来源目录**：`.trae/specs/f35-ux-soundscape`（只读）
- **映射来源**：`test_reports/f37/hsg/h14/a/inventory.json`、`test_reports/f37/hsg/h14/b/classification.json`
- **生成器**：`h14c-gen/v1`

## 一、本文件是什么（性质与边界）

- 这是**真实 task 锚点**的文档化映射，不是 legacy 86 归档，也不是合成样张。
- `asserted_status` 抄录 H-14a 的 `status_raw.value` 原文；`authority` 只认原四锚文档中显式的人类批准或 GN-004 结论。
- 本文件**不重新裁定** task 闭合，不把「任务已闭合」自动升格为人类权威，不把 GN-004 单侧结论写成 `human`。
- `status=declared` 是 claim **生命周期**（由 H-14a `status_bucket_derived=open` 映射：closed/terminal-dispatch→closed，open/partial→declared，not-started→unverified），**语义状态**见 §三原文引用。

## 二、四锚与证据索引

| 锚 | 存在 | 路径 |
|---|---|---|
| `spec.md` | 是 | `.trae/specs/f35-ux-soundscape/spec.md` |
| `topology.md` | 否 | `.trae/specs/f35-ux-soundscape/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f35-ux-soundscape/tasks.md` |
| `checklist.md` | 否 | `.trae/specs/f35-ux-soundscape/checklist.md` |
| `note.md` | 是 | `.trae/specs/f35-ux-soundscape/note.md` |
| `ledger/` | 否 | `.trae/specs/f35-ux-soundscape/ledger/` |

- 已存在：spec.md、tasks.md、note.md
- 缺失：topology.md、checklist.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f35-ux-soundscape/note.md`（kind=`file`）— `sha256:283601c0634afe5baeb390ac6df1806c56b63c258b3b42ddbf6b203acee65b85`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f35-ux-soundscape/note.md:5`）：

  > 三值总标：未闭合（设计面已闭合；验证面未闭合；裁决面未裁）

- **权威原文**（`.trae/specs/f35-ux-soundscape/note.md:5`）：

  > 裁决面未裁

- **权威归类**：H-14a `authority_raw=none` → 本 claim `authority.kind=none`、`authority.actor=none`；支持度标签 `none`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "① D1–D5 待裁；② 清单未经人类确认；③ 观测面/资产/持久化未实现；④ 双通道未执行；⑤ 四锚不齐（缺 topology/checklist）；⑥ 与 f26 启闭语义未实测", "evidence": ".trae/specs/f35-ux-soundscape/note.md:13"}

**H-14b 分类登记的条件 / 残余**

- D1-D5 待裁；四锚不齐；authority=none 不得伪造

**H-14a 登记的闭合证据**

- B0 普查 + 清单草案 = 设计面已闭合（验证面未闭合） — `.trae/specs/f35-ux-soundscape/note.md:48`；B0 设计交付 2026-10-21；21 事件

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f35-ux-soundscape/note.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f35-ux-soundscape.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261020_模块0_W1待裁与拓扑调整.md`
- `.trae/documents/20261020_模块0_W1拓扑复核与并行调优.md`

## 六、声明块（全文唯一，置于文档顶部）

