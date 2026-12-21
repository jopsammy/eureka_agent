# 任务锚点：f24-beta-final-freeze
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f24-beta-final-freeze",
      "subject": {
        "kind": "task",
        "id": "f24-beta-final-freeze"
      },
      "claim_type": "evidence",
      "asserted_status": "预留 / 未启动（2026-10-21 人类终裁登记）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g3"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "unverified",
      "body_hash": "sha256:7dd04ae63e40643268ac23afc6a80c26566e7287a384b7f470e120c7fcfc67a4",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f24-beta-final-freeze/spec.md",
          "hash": "sha256:a37efc90e269ce8e65027f7e28bd18ed26e81385337d4b8a9b072c0ca25dea5d"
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
        "dependency": "sha256:a37efc90e269ce8e65027f7e28bd18ed26e81385337d4b8a9b072c0ca25dea5d"
      },
      "provenance": "declared",
      "relations": []
    }
  ]
}
```

> **状态锚点 / 任务闭合与状态** · `claim_type=evidence` · scope=`f37/homura-s-gun` · `status=unverified`
>
> 本文件由 **H-14c** 从真实 `.trae` task 四锚与证据**映射**生成（staging，位于 `test_reports/f37/hsg/h14/documents/`）。机器可读声明只存在于顶部唯一的 `anchor-header` 块中；正文仅供人类阅读，不参与声明语义。

- **task 标题**：F24-β · 分发前最终基线复跑与再冻结 · 预留支线（spec.md）
- **来源目录**：`.trae/specs/f24-beta-final-freeze`（只读）
- **映射来源**：`test_reports/f37/hsg/h14/a/inventory.json`、`test_reports/f37/hsg/h14/b/classification.json`
- **生成器**：`h14c-gen/v1`

## 一、本文件是什么（性质与边界）

- 这是**真实 task 锚点**的文档化映射，不是 legacy 86 归档，也不是合成样张。
- `asserted_status` 抄录 H-14a 的 `status_raw.value` 原文；`authority` 只认原四锚文档中显式的人类批准或 GN-004 结论。
- 本文件**不重新裁定** task 闭合，不把「任务已闭合」自动升格为人类权威，不把 GN-004 单侧结论写成 `human`。
- `status=unverified` 是 claim **生命周期**（由 H-14a `status_bucket_derived=not-started` 映射：closed/terminal-dispatch→closed，open/partial→declared，not-started→unverified），**语义状态**见 §三原文引用。

## 二、四锚与证据索引

| 锚 | 存在 | 路径 |
|---|---|---|
| `spec.md` | 是 | `.trae/specs/f24-beta-final-freeze/spec.md` |
| `topology.md` | 是 | `.trae/specs/f24-beta-final-freeze/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f24-beta-final-freeze/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f24-beta-final-freeze/checklist.md` |
| `note.md` | 是 | `.trae/specs/f24-beta-final-freeze/note.md` |
| `ledger/` | 否 | `.trae/specs/f24-beta-final-freeze/ledger/` |

- 已存在：spec.md、topology.md、tasks.md、checklist.md、note.md
- 缺失：ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f24-beta-final-freeze/spec.md`（kind=`file`）— `sha256:a37efc90e269ce8e65027f7e28bd18ed26e81385337d4b8a9b072c0ca25dea5d`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f24-beta-final-freeze/spec.md:3`）：

  > 预留 / 未启动（2026-10-21 人类终裁登记）

- **权威原文**（`.trae/specs/f24-beta-final-freeze/spec.md:3`）：

  > **状态**：**预留 / 未启动**（2026-10-21 人类终裁登记）｜本支线不得被宣称为已执行

- **权威归类**：H-14a `authority_raw=human` → 本 claim `authority.kind=human`、`authority.actor=human`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "未启动：通道 A/B 全量复跑、R-00b 刷新、零劣化判定、再冻结、人类 [V]、GN-004 T3 均未开始；不得勾选为已完成", "evidence": ".trae/specs/f24-beta-final-freeze/checklist.md:23"}
- {"item": "f24 残余（B-07b / G2 UI / P5 R3/R5/R9）在 F24-β 激活时须重新核对；未闭合项不得被「再冻结」掩盖", "evidence": ".trae/specs/f24-beta-final-freeze/spec.md:48"}

**H-14b 分类登记的条件 / 残余**

- 四锚均为最小占位；预留/未启动；生成 deferred/not-started claim，不伪造 closure

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f24-beta-final-freeze/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f24-beta-final-freeze.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261020_模块0_W1拓扑复核与并行调优.md`

## 六、声明块（全文唯一，置于文档顶部）

