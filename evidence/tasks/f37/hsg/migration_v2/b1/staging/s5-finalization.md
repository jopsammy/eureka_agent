# 任务锚点：s5-finalization
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.s5-finalization",
      "subject": {
        "kind": "task",
        "id": "s5-finalization"
      },
      "claim_type": "evidence",
      "asserted_status": "规划闭合 + 人类批准（2026-10-16）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g1"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:77ddac34758c0622382401e242cc5bd24941682c94171fff50651a1ca36e7792",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/s5-finalization/spec.md",
          "hash": "sha256:6780a4839b72f3d0892fd16063bdc5af80dba80b1fdf64dbdb40f977741aa448"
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
        "dependency": "sha256:6780a4839b72f3d0892fd16063bdc5af80dba80b1fdf64dbdb40f977741aa448"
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

- **task 标题**：S5 收尾阶段 · 定形面（spec.md）——Eureka Agent
- **来源目录**：`.trae/specs/s5-finalization`（只读）
- **映射来源**：`test_reports/f37/hsg/h14/a/inventory.json`、`test_reports/f37/hsg/h14/b/classification.json`
- **生成器**：`h14c-gen/v1`

## 一、本文件是什么（性质与边界）

- 这是**真实 task 锚点**的文档化映射，不是 legacy 86 归档，也不是合成样张。
- `asserted_status` 抄录 H-14a 的 `status_raw.value` 原文；`authority` 只认原四锚文档中显式的人类批准或 GN-004 结论。
- 本文件**不重新裁定** task 闭合，不把「任务已闭合」自动升格为人类权威，不把 GN-004 单侧结论写成 `human`。
- `status=declared` 是 claim **生命周期**（由 H-14a `status_bucket_derived=partial` 映射：closed/terminal-dispatch→closed，open/partial→declared，not-started→unverified），**语义状态**见 §三原文引用。

## 二、四锚与证据索引

| 锚 | 存在 | 路径 |
|---|---|---|
| `spec.md` | 是 | `.trae/specs/s5-finalization/spec.md` |
| `topology.md` | 是 | `.trae/specs/s5-finalization/topology.md` |
| `tasks.md` | 是 | `.trae/specs/s5-finalization/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/s5-finalization/checklist.md` |
| `note.md` | 否 | `.trae/specs/s5-finalization/note.md` |
| `ledger/` | 否 | `.trae/specs/s5-finalization/ledger/` |

- 已存在：spec.md、topology.md、tasks.md、checklist.md
- 缺失：note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/s5-finalization/spec.md`（kind=`file`）— `sha256:a33d71a41c24fa5cdd00826917ffd3b57fc06fc4e87f508e8191854c2eaab524`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/s5-finalization/spec.md:157`）：

  > 规划闭合 + 人类批准（2026-10-16）

- **权威原文**（`.trae/specs/s5-finalization/spec.md:157`）：

  > 规划闭合 + 人类批准（2026-10-16）——9 支线四锚已产出、各过 GN-004 T1（警示放行）、逐支线 + 整体两级 GN-004 均无硬阻断

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "CP1 W1 收口 未闭合", "evidence": ".trae/specs/s5-finalization/checklist.md:35"}
- {"item": "CP2 W2 收口 / CP3 W3 收口 / CP4 UI 支线收口 / CP5 集群 + 全局回归 / CP6 交付前 T3 + 人类坐签 均未闭合", "evidence": ".trae/specs/s5-finalization/checklist.md:37"}
- {"item": "F7-1 旧试点目录 ID 冲突，待人类裁定", "evidence": ".trae/specs/s5-finalization/spec.md:146"}

**H-14b 分类登记的条件 / 残余**

- 规划闭合 / 执行未闭合

**H-14a 登记的闭合证据**

- CP0（S5 四锚齐备 + T1 审查通过）已闭合 — `.trae/specs/s5-finalization/checklist.md:34`；2026-10-14；GN-004 T1 警示放行、无 HARD/SOFT_BLOCK；人类 V1 批准
- 四锚齐备 — `.trae/specs/s5-finalization/spec.md:152`；spec.md / topology.md / tasks.md / checklist.md 同目录

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/s5-finalization/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/s5-finalization.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261017_模块0_S5W1波次启动.md`
- `.trae/documents/20261018_模块0_S5W1波次续推.md`

## 六、声明块（全文唯一，置于文档顶部）

