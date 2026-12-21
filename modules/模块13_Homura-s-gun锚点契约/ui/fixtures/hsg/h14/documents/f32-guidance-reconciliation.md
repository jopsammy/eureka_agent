# 任务锚点：f32-guidance-reconciliation
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f32-guidance-reconciliation",
      "subject": {
        "kind": "task",
        "id": "f32-guidance-reconciliation"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合（2026-10-18 人类批准「批准F32闭合」）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g4"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:3e959abcf2275d6491fd86c613943f96e6569040ea4a640ce034fd6d26f0de84",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f32-guidance-reconciliation/spec.md",
          "hash": "sha256:1f7181e1d86a308b17e3ecfe75e783bc112a0cfa315a112b9d14af5766515380"
        },
        {
          "kind": "file",
          "ref": ".trae/specs/f32-guidance-reconciliation/checklist.md",
          "hash": "sha256:c9bc05373d2a8949e22c90d02cc507936544850871e3ebfb4057161d0604a65a"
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
        "dependency": "sha256:1f7181e1d86a308b17e3ecfe75e783bc112a0cfa315a112b9d14af5766515380"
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

- **task 标题**：# f32 · 规则载体一致性与误导治理（一级事故整改）· 定形面（spec.md）
- **来源目录**：`.trae/specs/f32-guidance-reconciliation`（只读）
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
| `spec.md` | 是 | `.trae/specs/f32-guidance-reconciliation/spec.md` |
| `topology.md` | 是 | `.trae/specs/f32-guidance-reconciliation/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f32-guidance-reconciliation/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f32-guidance-reconciliation/checklist.md` |
| `note.md` | 是 | `.trae/specs/f32-guidance-reconciliation/note.md` |
| `ledger/` | 是 | `.trae/specs/f32-guidance-reconciliation/ledger/` |

- 已存在：spec.md、topology.md、tasks.md、checklist.md、note.md、ledger/
- 缺失：无

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f32-guidance-reconciliation/spec.md`（kind=`file`）— `sha256:1f7181e1d86a308b17e3ecfe75e783bc112a0cfa315a112b9d14af5766515380`
- `.trae/specs/f32-guidance-reconciliation/checklist.md`（kind=`file`）— `sha256:c9bc05373d2a8949e22c90d02cc507936544850871e3ebfb4057161d0604a65a`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f32-guidance-reconciliation/spec.md:186`）：

  > 已闭合（2026-10-18 人类批准「批准F32闭合」）

- **权威原文**（`.trae/specs/f32-guidance-reconciliation/checklist.md:52`）：

  > 已闭合（2026-10-18 人类批准「批准F32闭合」）——T3 第四次=警示放行；W1 已恢复；闭合批 = ledger/closure.md §六

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "残留处置随闭合收口：R-09 / U5 inline 偏差 / U8 / 人类活测交接", "evidence": ".trae/specs/f32-guidance-reconciliation/ledger/closure.md:131"}

**H-14a 登记的闭合证据**

- CP-f32-final = 已闭合 — `.trae/specs/f32-guidance-reconciliation/checklist.md:52`；2026-10-18 人类批准；T3 第四次=警示放行
- closure.md 状态 = 已闭合 — `.trae/specs/f32-guidance-reconciliation/ledger/closure.md:4`；status: 已闭合（2026-10-18 人类批准「批准F32闭合」）
- W0–W8 全链闭合 — `.trae/specs/f32-guidance-reconciliation/ledger/closure.md:126`；T1 四轮 / T3 第四次 = 警示放行 + 人类闭合

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f32-guidance-reconciliation/spec.md`；`.trae/specs/f32-guidance-reconciliation/checklist.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f32-guidance-reconciliation.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261017_模块0_f32传染源清除.md`
- `.trae/documents/20261017_模块0_规则载体误导一级事故.md`

## 六、声明块（全文唯一，置于文档顶部）

