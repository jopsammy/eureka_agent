# 任务锚点：s1-activation
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.s1-activation",
      "subject": {
        "kind": "task",
        "id": "s1-activation"
      },
      "claim_type": "closure",
      "asserted_status": "spec 状态：已闭合（2026-08-11，GN-004 T3 CAUTION-PASS 定稿）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g1"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:4bdd33c96a5de7eefcd3180d46efb138bf664a3aead4b5774b28983a4e38c089",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/s1-activation/spec.md",
          "hash": "sha256:ad53d4211e255263d98d15d1997c70839905867f309f02bd74a2d5f599f4fac2"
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
        "dependency": "sha256:ad53d4211e255263d98d15d1997c70839905867f309f02bd74a2d5f599f4fac2"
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

- **task 标题**：S1「能动」——施工 spec
- **来源目录**：`.trae/specs/s1-activation`（只读）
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
| `spec.md` | 是 | `.trae/specs/s1-activation/spec.md` |
| `topology.md` | 否 | `.trae/specs/s1-activation/topology.md` |
| `tasks.md` | 是 | `.trae/specs/s1-activation/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/s1-activation/checklist.md` |
| `note.md` | 否 | `.trae/specs/s1-activation/note.md` |
| `ledger/` | 否 | `.trae/specs/s1-activation/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md
- 缺失：topology.md、note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/s1-activation/spec.md`（kind=`file`）— `sha256:ad53d4211e255263d98d15d1997c70839905867f309f02bd74a2d5f599f4fac2`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/s1-activation/spec.md:16`）：

  > spec 状态：已闭合（2026-08-11，GN-004 T3 CAUTION-PASS 定稿）

- **权威原文**（`.trae/specs/s1-activation/spec.md:205`）：

  > T3（定稿，2026-08-11）：GN-004 复审结论：CAUTION-PASS（警示放行 → 有条件闭合）——S1 纸面上可正式宣布闭合

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "bash 绕过缺口处置归 S3a", "evidence": ".trae/specs/s1-activation/spec.md:212"}
- {"item": "步骤⑦（断连重连）可选未执行", "evidence": ".trae/specs/s1-activation/spec.md:212"}
- {"item": "台账 actual agent id 真实 UUID 缺失（S2 起执行期回填）", "evidence": ".trae/specs/s1-activation/spec.md:212"}

**H-14a 登记的闭合证据**

- 阶段集成验证四门槛全通过并留痕 — `.trae/specs/s1-activation/spec.md:204`；四门槛 ①-④ 全部通过；人类闭合审查 7 步骤 ①②③④⑤ 通过、⑥语义修订、⑦可选未执行
- S1 正式闭合 — `.trae/specs/s1-activation/spec.md:212`；2026-08-11；GN-004 T3 CAUTION-PASS 定稿

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/s1-activation/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/s1-activation.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20260811_S1_阶段集成验证记录.md`
- `.trae/documents/20260805_S1前置_二次刺探结论.md`

## 六、声明块（全文唯一，置于文档顶部）

