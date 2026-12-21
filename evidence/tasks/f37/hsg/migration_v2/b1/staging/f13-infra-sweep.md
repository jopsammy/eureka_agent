# 任务锚点：f13-infra-sweep
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f13-infra-sweep",
      "subject": {
        "kind": "task",
        "id": "f13-infra-sweep"
      },
      "claim_type": "closure",
      "asserted_status": "**已闭合**（2026-09-30）——B0~B7.5 全闭合 + T9 收尾扩展批（E1~E30）+ T9-N 全批收口 + **T10′（E31~E37）七项全闭合**",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g2"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:e8205dccaa3875027098c9285034cfd56efd2a87fcac3916e9485bf5c3d8a0e2",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f13-infra-sweep/spec.md",
          "hash": "sha256:b7c32263cca3b78553586d1ab3defdf7038fb08299269511d82c7f58a28027e1"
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
        "dependency": "sha256:b7c32263cca3b78553586d1ab3defdf7038fb08299269511d82c7f58a28027e1"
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

- **task 标题**：# f13 基建全谱扫测（T17 增强）——施工 spec
- **来源目录**：`.trae/specs/f13-infra-sweep`（只读）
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
| `spec.md` | 是 | `.trae/specs/f13-infra-sweep/spec.md` |
| `topology.md` | 否 | `.trae/specs/f13-infra-sweep/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f13-infra-sweep/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f13-infra-sweep/checklist.md` |
| `note.md` | 否 | `.trae/specs/f13-infra-sweep/note.md` |
| `ledger/` | 否 | `.trae/specs/f13-infra-sweep/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md
- 缺失：topology.md、note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f13-infra-sweep/spec.md`（kind=`file`）— `sha256:b7c32263cca3b78553586d1ab3defdf7038fb08299269511d82c7f58a28027e1`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f13-infra-sweep/spec.md:4`）：

  > **已闭合**（2026-09-30）——B0~B7.5 全闭合 + T9 收尾扩展批（E1~E30）+ T9-N 全批收口 + **T10′（E31~E37）七项全闭合**

- **权威原文**（`.trae/specs/f13-infra-sweep/spec.md:4`）：

  > **T8⑤ H2 人类终审签收**（2026-09-30「认可并批准」）+ ⑥ 上游承接回写 + ⑦ 支线闭合登记；**GN-004 终审 = 警示放行（无 `[SOFT_BLOCK]`，`ledger/48`）**

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "呈人类项 7 条待终验", "evidence": ".trae/specs/f13-infra-sweep/spec.md:4"}
- {"item": "E24 三值 = 当前不可判定（断点收窄至「桥之前」）", "evidence": ".trae/specs/f13-infra-sweep/tasks.md:4"}
- {"item": "T17 逐案映射中 8 项「部分达成」在 converge-s45-unified/checklist §三 保持未勾（残留登记）", "evidence": ".trae/specs/f13-infra-sweep/spec.md:4"}

**H-14a 登记的闭合证据**

- GN-004 终审 = 警示放行 · 无硬阻断 · 无 [SOFT_BLOCK]（ledger/48） — `.trae/specs/f13-infra-sweep/checklist.md:154`；ledger/48；无 SOFT_BLOCK
- T9-N 全批收口：E29-β 达标收口（R4） — `.trae/specs/f13-infra-sweep/tasks.md:4`；E29-β / R4
- 覆盖矩阵 189 格全非空（✅67/⛔33/➖89）+ 红先证 3/3 判据非恒真 — `.trae/specs/f13-infra-sweep/checklist.md:23`；189 格 / 3/3

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f13-infra-sweep/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f13-infra-sweep.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20260924_模块0_f13纪律增强与设计决策批.md`
- `.trae/documents/f13-infra-sweep/note/00_支线总纲与进度.md`
- `.trae/documents/f13-infra-sweep/ledger/48_GN004_E族第二批终审.md`

## 六、声明块（全文唯一，置于文档顶部）

