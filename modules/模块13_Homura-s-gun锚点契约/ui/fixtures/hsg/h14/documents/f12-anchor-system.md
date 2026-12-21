# 任务锚点：f12-anchor-system
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f12-anchor-system",
      "subject": {
        "kind": "task",
        "id": "f12-anchor-system"
      },
      "claim_type": "closure",
      "asserted_status": "**已闭合**——**已闭合** = T0 前置 / T1 理论总纲 / T2 + T11.4 `rules-8` …",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g2"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:1b60b61b918b49c7c0a66d07be0a1f4cace12abe089a3f60f8993f1650c2bc20",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f12-anchor-system/spec.md",
          "hash": "sha256:543f516f0bb4b6fa7496a49b0f8b7d5d3d08533cac82664393912d095141c5a9"
        },
        {
          "kind": "file",
          "ref": ".trae/specs/f12-anchor-system/checklist.md",
          "hash": "sha256:9bb6959f9233e7c4033eca517330b7ffb1e1c96c4a9ae30d6a47c9b952e321a8"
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
        "dependency": "sha256:543f516f0bb4b6fa7496a49b0f8b7d5d3d08533cac82664393912d095141c5a9"
      },
      "provenance": "declared",
      "relations": []
    }
  ]
}
```

> **结构锚点 / 契约与架构** · `claim_type=closure` · scope=`f37/homura-s-gun` · `status=closed`
>
> 本文件由 **H-14c** 从真实 `.trae` task 四锚与证据**映射**生成（staging，位于 `test_reports/f37/hsg/h14/documents/`）。机器可读声明只存在于顶部唯一的 `anchor-header` 块中；正文仅供人类阅读，不参与声明语义。

- **task 标题**：# F12 · 锚点体系建立 Spec
- **来源目录**：`.trae/specs/f12-anchor-system`（只读）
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
| `spec.md` | 是 | `.trae/specs/f12-anchor-system/spec.md` |
| `topology.md` | 否 | `.trae/specs/f12-anchor-system/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f12-anchor-system/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f12-anchor-system/checklist.md` |
| `note.md` | 否 | `.trae/specs/f12-anchor-system/note.md` |
| `ledger/` | 否 | `.trae/specs/f12-anchor-system/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md
- 缺失：topology.md、note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f12-anchor-system/spec.md`（kind=`file`）— `sha256:543f516f0bb4b6fa7496a49b0f8b7d5d3d08533cac82664393912d095141c5a9`
- `.trae/specs/f12-anchor-system/checklist.md`（kind=`file`）— `sha256:9bb6959f9233e7c4033eca517330b7ffb1e1c96c4a9ae30d6a47c9b952e321a8`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f12-anchor-system/spec.md:16`）：

  > **已闭合**——**已闭合** = T0 前置 / T1 理论总纲 / T2 + T11.4 `rules-8` …

- **权威原文**（`.trae/specs/f12-anchor-system/checklist.md:157`）：

  > C1 四轮（K1/K1b/K1c/K1d）+ K2 + K3 全部警示放行、无 `[SOFT_BLOCK]`；T1~T10 全闭合；`V1`~`V4` 已获批、`V5` 未触发（理由已登记）⇒ 本 checklist 全部项均已勾选，F12 支线闭合。

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "V5 未触发（T9.2' 裁决「不需新开一册」，理由已登记）", "evidence": ".trae/specs/f12-anchor-system/spec.md:16"}

**H-14a 登记的闭合证据**

- K3（交付前 GN-004 C3）已完成（警示放行；无 [SOFT_BLOCK]；3 观察项已处置）⇒ 支线闭合 — `.trae/specs/f12-anchor-system/spec.md:16`；K3 警示放行 / 3 观察项
- 器械复跑 selftest rc=0（22 组 / 121 断言 / 0 失败）+ verify_routing 真断链 7 = 基线 — `.trae/specs/f12-anchor-system/spec.md:17`；22 组 / 121 断言 / 0 失败；断链 7
- 零丢失对账通过（旧根级手册全文逐字节 ⊆ 族实例）；禁区零触碰 — `.trae/specs/f12-anchor-system/spec.md:17`；public/ 零改动；rules-0~7 零改动

## 五、关系

- `part_of`：`structural` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f12-anchor-system/spec.md`；`.trae/specs/f12-anchor-system/checklist.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f12-anchor-system.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20260922_模块0_锚点体系建立.md`
- `.trae/documents/20260922_模块0_锚点体系分册校正.md`

## 六、声明块（全文唯一，置于文档顶部）

