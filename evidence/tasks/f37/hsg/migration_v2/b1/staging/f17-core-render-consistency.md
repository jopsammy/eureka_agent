# 任务锚点：f17-core-render-consistency
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f17-core-render-consistency",
      "subject": {
        "kind": "task",
        "id": "f17-core-render-consistency"
      },
      "claim_type": "closure",
      "asserted_status": "**已闭合（F17 支线，2026-10-09 人类批准「门口保留，锚点对齐，批准闭合 F17」）**",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g2"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:0f0a4cadf20f64cfaa6291f8395089cb0750e4453f5475ee9314c25e6fe32869",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/documents/archive/anchors/branches/f17-core-render-consistency/spec.md",
          "hash": "sha256:bda48221ec7ac0948d08b03feddfc0723012d39b6ee9c07c68eb6199c34c87cc"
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
        "dependency": "sha256:bda48221ec7ac0948d08b03feddfc0723012d39b6ee9c07c68eb6199c34c87cc"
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

- **task 标题**：# F17 — 核-渲染一致性（"慢"与"割裂"）—— spec
- **来源目录**：`.trae/specs/f17-core-render-consistency`（只读）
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
| `spec.md` | 是 | `.trae/specs/f17-core-render-consistency/spec.md` |
| `topology.md` | 否 | `.trae/specs/f17-core-render-consistency/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f17-core-render-consistency/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f17-core-render-consistency/checklist.md` |
| `note.md` | 是 | `.trae/specs/f17-core-render-consistency/note.md` |
| `ledger/` | 否 | `.trae/specs/f17-core-render-consistency/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md、note.md
- 缺失：topology.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/documents/archive/anchors/branches/f17-core-render-consistency/spec.md`（kind=`file`）— `sha256:bda48221ec7ac0948d08b03feddfc0723012d39b6ee9c07c68eb6199c34c87cc`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/documents/archive/anchors/branches/f17-core-render-consistency/spec.md:8`）：

  > **已闭合（F17 支线，2026-10-09 人类批准「门口保留，锚点对齐，批准闭合 F17」）**

- **权威原文**（`.trae/documents/archive/anchors/branches/f17-core-render-consistency/spec.md:8`）：

  > 2026-10-09 人类批准「门口保留，锚点对齐，批准闭合 F17」……+ GN-004 警示放行（CAUTION-PASS）

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "B3-P3~P5 未跑（残余显式登记，见 note §五-5 + F17_CLOSURE.md）", "evidence": ".trae/documents/archive/anchors/branches/f17-core-render-consistency/spec.md:8"}

**H-14b 分类登记的条件 / 残余**

- 冷蔵桩：权威取 archive

**H-14a 登记的闭合证据**

- B3-P2 修复落盘（useDelegatedSubagentBlocks.ts 订阅收窄）+ 双通道独立验证（因果级闭合） — `.trae/documents/archive/anchors/branches/f17-core-render-consistency/spec.md:8`；CAUTION-PASS
- 本 spec = F17 闭合权威口径（状态行 + 判据 + 残余） — `.trae/documents/archive/anchors/branches/f17-core-render-consistency/spec.md:17`；2026-10-13 锚点净化裁定

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/documents/archive/anchors/branches/f17-core-render-consistency/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f17-core-render-consistency.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261009_模块0_F17支线闭合登记.md`
- `.trae/documents/20261005_模块0_F17_E1核渲染一致性图景.md`
- `.trae/documents/20261006_模块0_F17R5断线自愈与断面续接设计.md`
- `.trae/documents/20261007_模块0_F17R6分帧揭示与提交调度.md`
- `.trae/documents/20261009_模块0_F17R7B3P2订阅窄化修复.md`

## 六、声明块（全文唯一，置于文档顶部）

