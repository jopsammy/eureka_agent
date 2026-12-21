# 任务锚点：f9-blackbox
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f9-blackbox",
      "subject": {
        "kind": "task",
        "id": "f9-blackbox"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合（2026-09-22 人类 [V] 批准闭合，blackbox 支线全面收官）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g2"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:995b2327aff67e42db0f232608d61ceaffbadf9adbbb9067e9fd416a38f3d0c2",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f9-blackbox/spec.md",
          "hash": "sha256:a360af21ec4fca0f6536f903eeaaa943bf0964cfed38f1c8f0ce465c30cdfed2"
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
        "dependency": "sha256:a360af21ec4fca0f6536f903eeaaa943bf0964cfed38f1c8f0ce465c30cdfed2"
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

- **task 标题**：# f9 黑盒真相感知系统 —— 计划（spec）
- **来源目录**：`.trae/specs/f9-blackbox`（只读）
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
| `spec.md` | 是 | `.trae/specs/f9-blackbox/spec.md` |
| `topology.md` | 否 | `.trae/specs/f9-blackbox/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f9-blackbox/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f9-blackbox/checklist.md` |
| `note.md` | 否 | `.trae/specs/f9-blackbox/note.md` |
| `ledger/` | 否 | `.trae/specs/f9-blackbox/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md
- 缺失：topology.md、note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f9-blackbox/spec.md`（kind=`file`）— `sha256:a360af21ec4fca0f6536f903eeaaa943bf0964cfed38f1c8f0ce465c30cdfed2`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f9-blackbox/spec.md:4`）：

  > 已闭合（2026-09-22 人类 [V] 批准闭合，blackbox 支线全面收官）

- **权威原文**（`.trae/specs/f9-blackbox/spec.md:192`）：

  > **→ 2026-09-22 人类 [V] 批准闭合（终态）**：「批准。至此 blackbox 支线全面闭合。更新所有锚点，对齐现状」

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "遗留观察项（非阻断备查）：O-2 extras hover 全量 / O-5 判据线字面量 / O-7 cherry 单文件复跑纪律 / O-8 execution_failed 对称预置", "evidence": ".trae/specs/f9-blackbox/spec.md:192"}

**H-14a 登记的闭合证据**

- 闸门 1 全绿：模块10 14 文件 129 passed + tsc 0 / cherry blackbox 46 / main 1262·0 failed / 契约 49 — `.trae/specs/f9-blackbox/spec.md:15`；129 passed / 46 / 1262·0 failed / 49
- GN-004 交付前审查 = 警示放行（CAUTION-PASS，无 [SOFT_BLOCK]，2026-09-19） — `.trae/specs/f9-blackbox/spec.md:4`；CAUTION-PASS
- 三段交接 (2) 交接状态 = 已闭合（2026-09-22） — `.trae/specs/f9-blackbox/spec.md:220`；已闭合

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f9-blackbox/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f9-blackbox.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20260915_模块10_BlackBox真相感知系统规划_oc_ds.md`
- `.trae/documents/20260918_模块10_f9黑盒契约冻结.md`
- `.trae/documents/20260919_模块0_GN004批5T8交付前审查.md`
- `.trae/documents/20260922_模块10_blackbox措辞层设计.md`
- `.trae/documents/20260929_模块10_blackbox补面P0.md`
- `.trae/documents/20260929_模块10_blackbox导出覆盖度荟萃与补面设计.md`
- `.trae/documents/20261001_模块10_blackbox导出增强E50.md`
- `.trae/documents/20261001_模块10_blackbox语义化导出E57.md`

## 六、声明块（全文唯一，置于文档顶部）

