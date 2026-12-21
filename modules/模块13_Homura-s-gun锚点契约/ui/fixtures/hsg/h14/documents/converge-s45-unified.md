# 任务锚点：converge-s45-unified
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.converge-s45-unified",
      "subject": {
        "kind": "task",
        "id": "converge-s45-unified"
      },
      "claim_type": "closure",
      "asserted_status": "状态 = 已闭合（2026-10-13 人类裁决「S4.5正式全部闭合」= MVP-1 达成）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g1"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:f02adee295e051cf8724561a21cd3c22e464d4b1a1206ccd21da31c4a4958593",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/converge-s45-unified/spec.md",
          "hash": "sha256:4e28d661e0659985d7a933d3aea82f58741f4d0f2aa54f4f3673899481d041de"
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
        "actor": "human+gn004",
        "decided_at": "2026-11-01T19:20:00+08:00"
      },
      "valid_until": {
        "dependency": "sha256:4e28d661e0659985d7a933d3aea82f58741f4d0f2aa54f4f3673899481d041de"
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

- **task 标题**：S4.5「统一闭合」（协同 · MVP-1）——施工 spec
- **来源目录**：`.trae/specs/converge-s45-unified`（只读）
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
| `spec.md` | 是 | `.trae/specs/converge-s45-unified/spec.md` |
| `topology.md` | 否 | `.trae/specs/converge-s45-unified/topology.md` |
| `tasks.md` | 是 | `.trae/specs/converge-s45-unified/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/converge-s45-unified/checklist.md` |
| `note.md` | 否 | `.trae/specs/converge-s45-unified/note.md` |
| `ledger/` | 否 | `.trae/specs/converge-s45-unified/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md
- 缺失：topology.md、note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/converge-s45-unified/spec.md`（kind=`file`）— `sha256:4e28d661e0659985d7a933d3aea82f58741f4d0f2aa54f4f3673899481d041de`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/converge-s45-unified/spec.md:3`）：

  > 状态 = 已闭合（2026-10-13 人类裁决「S4.5正式全部闭合」= MVP-1 达成）

- **权威原文**（`.trae/specs/converge-s45-unified/spec.md:3`）：

  > GN-004 T3〔合并交付前审查〕+ 人类批准 MVP-1

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "残余：T17 8 部分达成 / T16 残余 / f13 呈人类 7 条 / F19 P2c / F20 批1~4 残余 / F21 残余 / f14 E51-b+I9-#4 → current-note 七字段④", "evidence": ".trae/specs/converge-s45-unified/spec.md:4"}

**H-14a 登记的闭合证据**

- GN-004 T3 通过 + 人类批准 MVP-1 — `.trae/specs/converge-s45-unified/checklist.md:203`；2026-10-13 收口批
- 回归终值 — `.trae/specs/converge-s45-unified/checklist.md:4`；modules 874 / main 1131 / renderer 3131 / browser 66
- T14 闭合记录 — `.trae/specs/converge-s45-unified/checklist.md:104`；main 1131+8skip+1error / renderer 3174+21skip / browser 64 / modules 874+14sub / integration 12

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/converge-s45-unified/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/converge-s45-unified.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261013_模块0_S4.5闭合登记与锚点净化.md`
- `.trae/documents/20261013_模块0_S4.5支线冷藏收纳.md`
- `.trae/documents/20260904_模块0_S4.5GN004审查记录归档.md`
- `.trae/documents/20260831_模块0_四端幂等性设计勘察与增强方案.md`

## 六、声明块（全文唯一，置于文档顶部）

