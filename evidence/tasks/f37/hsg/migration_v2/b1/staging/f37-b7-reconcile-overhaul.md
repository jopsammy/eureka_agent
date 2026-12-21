# 任务锚点：f37-b7-reconcile-overhaul
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f37-b7-reconcile-overhaul",
      "subject": {
        "kind": "task",
        "id": "f37-b7-reconcile-overhaul"
      },
      "claim_type": "evidence",
      "asserted_status": "W7 共享真实回合未跑、B7 未闭合、CH-1 仍 `awaiting_human`",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g4"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:32bad5cd7bf7dea8a1d4470d0b586160908e8355264a90849a5c85379705be65",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f37-b7-reconcile-overhaul/spec.md",
          "hash": "sha256:e0c975f671cace20cdc55d0530abf1b50e48616d25322025d9764726fa4538ff"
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
        "dependency": "sha256:e0c975f671cace20cdc55d0530abf1b50e48616d25322025d9764726fa4538ff"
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

- **task 标题**：# f37 · B7 对账重构（LDR 分层派生对账）· 定形面（spec.md）
- **来源目录**：`.trae/specs/f37-b7-reconcile-overhaul`（只读）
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
| `spec.md` | 是 | `.trae/specs/f37-b7-reconcile-overhaul/spec.md` |
| `topology.md` | 是 | `.trae/specs/f37-b7-reconcile-overhaul/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f37-b7-reconcile-overhaul/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f37-b7-reconcile-overhaul/checklist.md` |
| `note.md` | 否 | `.trae/specs/f37-b7-reconcile-overhaul/note.md` |
| `ledger/` | 否 | `.trae/specs/f37-b7-reconcile-overhaul/ledger/` |

- 已存在：spec.md、topology.md、tasks.md、checklist.md
- 缺失：note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f37-b7-reconcile-overhaul/spec.md`（kind=`file`）— `sha256:2ad739a8eacc2fbfcde15a7d2543546eb8bdc92a186ceb954774f85000b7d54a`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f37-b7-reconcile-overhaul/spec.md:5`）：

  > W7 共享真实回合未跑、B7 未闭合、CH-1 仍 `awaiting_human`

- **权威原文**（`.trae/specs/f37-b7-reconcile-overhaul/spec.md:359`）：

  > **批准四锚（2026-10-28 最终裁决 1–7）**

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "CH-1 仍 awaiting_human（public 未改，仍 1.0.0）", "evidence": ".trae/specs/f37-b7-reconcile-overhaul/checklist.md:28"}
- {"item": "C-f37-9（W7 桥稳定门）未闭合（部分）：共享真实回合未跑", "evidence": ".trae/specs/f37-b7-reconcile-overhaul/checklist.md:315"}
- {"item": "C-f37-10（契约）未闭合", "evidence": ".trae/specs/f37-b7-reconcile-overhaul/checklist.md:316"}
- {"item": "W7-01/04/05/06 未闭合", "evidence": ".trae/specs/f37-b7-reconcile-overhaul/spec.md:36"}
- {"item": "CH-1 = f37-ch1-u1-pyi-1.1.0-20261029，awaiting_human", "evidence": ".trae/specs/f37-b7-reconcile-overhaul/checklist.md:391"}
- {"item": "B7 未闭合（spec 状态行原文；W7 共享真实回合未跑）", "evidence": ".trae/specs/f37-b7-reconcile-overhaul/spec.md:5"}

**H-14b 分类登记的条件 / 残余**

- 已冻结为 f37-homura-s-gun predecessor；CH-1 仍 awaiting_human

**H-14a 登记的闭合证据**

- C-f37-1 = 已闭合（人类批准；2026-10-28） — `.trae/specs/f37-b7-reconcile-overhaul/checklist.md:43`；人类批准 2026-10-28
- W1–W6 代码/测试已落地；W7-02 SI 绿 — `.trae/specs/f37-b7-reconcile-overhaul/checklist.md:27`；W7-03 共享手动 tick 绿
- W7 修复组 = 已闭合（代码/测试） — `.trae/specs/f37-b7-reconcile-overhaul/checklist.md:319`；166 passed + 34 subtests；桥核心 94
- G-F37-0 r2 = CAUTION-PASS（无 P0；P1 已修） — `.trae/specs/f37-b7-reconcile-overhaul/checklist.md:266`；ses_e7cf5a35fffeQPfev30XN6lzuX

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f37-b7-reconcile-overhaul/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f37-b7-reconcile-overhaul.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）
- `relation_note`：`f37-b7-reconcile-overhaul` 与 `f37-homura-s-gun` 为 predecessor / 活跃 关系；本文件**并列抄录**，不裁定生效关系。

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261028_模块0_B7裁决与f37基线.md`
- `.trae/documents/20261028_模块0_B7对账重构设计与裁决.md`
- `.trae/documents/20261028_模块0_桥B7对账自旋根因与方案呈报.md`
- `.trae/documents/20260902_模块0_B7插桩移除与四套件对账.md`

## 六、声明块（全文唯一，置于文档顶部）

