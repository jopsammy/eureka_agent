# 任务锚点：popper-sword
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.popper-sword",
      "subject": {
        "kind": "task",
        "id": "popper-sword"
      },
      "claim_type": "closure",
      "asserted_status": "T1-T6 已闭合、T7 待人类终裁",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g2"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:97c19e81e8f222c49b81564a4952a2ddd438090dce73016beb5a69bef49d28cf",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/popper-sword/spec.md",
          "hash": "sha256:9370c4cf4bad57073161ca6efd2f910fe4894db0df2dcdef6894c1758b0fe6c7"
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
        "kind": "gn004",
        "actor": "gn004",
        "decided_at": "2026-11-01T19:20:00+08:00"
      },
      "valid_until": {
        "dependency": "sha256:9370c4cf4bad57073161ca6efd2f910fe4894db0df2dcdef6894c1758b0fe6c7"
      },
      "provenance": "declared",
      "relations": []
    }
  ]
}
```

> **工艺锚点 / 方法与实践案例** · `claim_type=closure` · scope=`f37/homura-s-gun` · `status=declared`
>
> 本文件由 **H-14c** 从真实 `.trae` task 四锚与证据**映射**生成（staging，位于 `test_reports/f37/hsg/h14/documents/`）。机器可读声明只存在于顶部唯一的 `anchor-header` 块中；正文仅供人类阅读，不参与声明语义。

- **task 标题**：# 波普尔之剑——对抗性验证方法论固化：施工 spec
- **来源目录**：`.trae/specs/popper-sword`（只读）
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
| `spec.md` | 是 | `.trae/specs/popper-sword/spec.md` |
| `topology.md` | 否 | `.trae/specs/popper-sword/topology.md` |
| `tasks.md` | 是 | `.trae/specs/popper-sword/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/popper-sword/checklist.md` |
| `note.md` | 是 | `.trae/specs/popper-sword/note.md` |
| `ledger/` | 否 | `.trae/specs/popper-sword/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md、note.md
- 缺失：topology.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/popper-sword/spec.md`（kind=`file`）— `sha256:9370c4cf4bad57073161ca6efd2f910fe4894db0df2dcdef6894c1758b0fe6c7`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/popper-sword/spec.md:12`）：

  > T1-T6 已闭合、T7 待人类终裁

- **权威原文**（`.trae/specs/popper-sword/spec.md:13`）：

  > GN-004 T1 审查记录：**已完成（五轮 CAUTION-PASS）**

- **权威归类**：H-14a `authority_raw=gn004` → 本 claim `authority.kind=gn004`、`authority.actor=gn004`；支持度标签 `asserted`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "T7 人类终裁（待人类完成真实实践测试后裁决）", "evidence": ".trae/specs/popper-sword/note.md:11"}
- {"item": "纯语义自主召回 = 仍 0 样本；双调度条款 = 仍 0 触发样本", "evidence": ".trae/specs/popper-sword/note.md:12"}

**H-14b 分类登记的条件 / 残余**

- T7 待人类终裁；不得升格为 human

**H-14a 登记的闭合证据**

- 三 skill 已产出并经五轮 GN-004 审查全部 CAUTION-PASS — `.trae/specs/popper-sword/note.md:8`；五轮 CAUTION-PASS
- T6 评测：trigger 24/24、exec 17/17 方案级 — `.trae/specs/popper-sword/note.md:10`；24/24 / 17/17
- 三 skill 均有 quick_validate + behavior_sim 全绿（当前 84/84） — `.trae/specs/popper-sword/note.md:14`；84/84

## 五、关系

- `part_of`：`craft` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/popper-sword/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/popper-sword.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20260827_波普尔之剑_方法论md定稿.md`
- `.trae/documents/20260828_波普尔之剑_AC适配登记.md`
- `.trae/documents/20260912_模块0_波普尔之剑三组件优化.md`
- `.trae/documents/20260912_模块0_波普尔之剑路由与证据强度收窄.md`
- `.trae/documents/20261007_模块0_波普尔之剑手法库回填增强.md`
- `.trae/documents/临时波普尔之剑行为记录0912.md`

## 六、声明块（全文唯一，置于文档顶部）

