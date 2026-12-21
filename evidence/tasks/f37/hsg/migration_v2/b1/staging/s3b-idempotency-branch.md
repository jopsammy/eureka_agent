# 任务锚点：s3b-idempotency-branch
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.s3b-idempotency-branch",
      "subject": {
        "kind": "task",
        "id": "s3b-idempotency-branch"
      },
      "claim_type": "evidence",
      "asserted_status": "已批准并实施中（Task 1-3 已闭合）→ 2026-08-31 人类裁决：本分支被 S4.5「统一闭合」吸收",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g1"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:a3a6670cafc886e183886ed725cd2d6fbf6d2532a1d9bfde7ad6799c64401dbe",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/s3b-idempotency-branch/spec.md",
          "hash": "sha256:99a86b51d48a4c5f62ddc61155ebecc1f7f3656fb1d3e687f1112ffb473c281e"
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
        "dependency": "sha256:99a86b51d48a4c5f62ddc61155ebecc1f7f3656fb1d3e687f1112ffb473c281e"
      },
      "provenance": "declared",
      "relations": []
    }
  ]
}
```

> **状态锚点 / 任务闭合与状态** · `claim_type=evidence` · scope=`f37/homura-s-gun` · `status=closed`
>
> 本文件由 **H-14c** 从真实 `.trae` task 四锚与证据**映射**生成（staging，位于 `test_reports/f37/hsg/h14/documents/`）。机器可读声明只存在于顶部唯一的 `anchor-header` 块中；正文仅供人类阅读，不参与声明语义。

- **task 标题**：S3b 修正分支「四端幂等性架构增强」——施工 spec
- **来源目录**：`.trae/specs/s3b-idempotency-branch`（只读）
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
| `spec.md` | 是 | `.trae/specs/s3b-idempotency-branch/spec.md` |
| `topology.md` | 否 | `.trae/specs/s3b-idempotency-branch/topology.md` |
| `tasks.md` | 是 | `.trae/specs/s3b-idempotency-branch/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/s3b-idempotency-branch/checklist.md` |
| `note.md` | 否 | `.trae/specs/s3b-idempotency-branch/note.md` |
| `ledger/` | 否 | `.trae/specs/s3b-idempotency-branch/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md
- 缺失：topology.md、note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/s3b-idempotency-branch/spec.md`（kind=`file`）— `sha256:99a86b51d48a4c5f62ddc61155ebecc1f7f3656fb1d3e687f1112ffb473c281e`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/s3b-idempotency-branch/spec.md:15`）：

  > 已批准并实施中（Task 1-3 已闭合）→ 2026-08-31 人类裁决：本分支被 S4.5「统一闭合」吸收

- **权威原文**（`.trae/specs/s3b-idempotency-branch/spec.md:15`）：

  > 2026-08-31 人类裁决：本分支被 S4.5「统一闭合」吸收

- **权威归类**：H-14a `authority_raw=human` → 本 claim `authority.kind=human`、`authority.actor=human`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "Task 4-10 与 §三 第七轮活测已转籍 S4.5，本清单下半部未勾项", "evidence": ".trae/specs/s3b-idempotency-branch/checklist.md:5"}
- {"item": "导航可发现性落地仍需人工目视/UI 可见性判定", "evidence": ".trae/specs/s3b-idempotency-branch/checklist.md:25"}

**H-14b 分类登记的条件 / 残余**

- 终态处置：被 S4.5 吸收

**H-14a 登记的闭合证据**

- Task 1-3 已闭合，保留为 S4.5 输入资产；Task 4-10 与第七轮活测转籍 — `.trae/specs/s3b-idempotency-branch/checklist.md:5`；转籍声明（2026-09-12 锚点对齐）
- 回归基线数值 — `.trae/specs/s3b-idempotency-branch/checklist.md:4`；vitest main 936 passed/8 skipped；renderer 3089；modules 808+14sub；integration 12

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/s3b-idempotency-branch/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/s3b-idempotency-branch.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）
- `terminal_dispatch`：终态处置（冻结 / 吸收 / 冷藏），生命周期记为 `closed`；处置关系以四锚原文为准，不在此新建边。

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20260831_模块0_四端幂等性设计勘察与增强方案.md`
- `.trae/documents/20260901_模块0_P0幂等化与灰度计数.md`
- `.trae/documents/20260901_模块0_P3渲染层反应式幂等.md`

## 六、声明块（全文唯一，置于文档顶部）

