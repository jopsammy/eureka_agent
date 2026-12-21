# 任务锚点：f29-runtime-config
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f29-runtime-config",
      "subject": {
        "kind": "task",
        "id": "f29-runtime-config"
      },
      "claim_type": "evidence",
      "asserted_status": "**11 工作包均未开始执行**（下一断面 = V2 门 → WP0 → 波次执行）。三值：四锚 = `未闭合`（T1 已过）。",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g4"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:473dbab90012098c8af01464e8d81a237b6bdc0035f714c93f01c73d3669e375",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f29-runtime-config/spec.md",
          "hash": "sha256:648408b4c667181887194ec4dcde8231daa83026f08785e39bd60b8178eac8df"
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
        "dependency": "sha256:648408b4c667181887194ec4dcde8231daa83026f08785e39bd60b8178eac8df"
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

- **task 标题**：# f29 · 运行时配置体系 · 定形面（spec.md）
- **来源目录**：`.trae/specs/f29-runtime-config`（只读）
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
| `spec.md` | 是 | `.trae/specs/f29-runtime-config/spec.md` |
| `topology.md` | 是 | `.trae/specs/f29-runtime-config/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f29-runtime-config/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f29-runtime-config/checklist.md` |
| `note.md` | 是 | `.trae/specs/f29-runtime-config/note.md` |
| `ledger/` | 否 | `.trae/specs/f29-runtime-config/ledger/` |

- 已存在：spec.md、topology.md、tasks.md、checklist.md、note.md
- 缺失：ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f29-runtime-config/spec.md`（kind=`file`）— `sha256:fcb76f72ffbb45f1b58839235157d1d97bfa9b5221f4183291e406ad28877f5f`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f29-runtime-config/spec.md:209`）：

  > **11 工作包均未开始执行**（下一断面 = V2 门 → WP0 → 波次执行）。三值：四锚 = `未闭合`（T1 已过）。

- **权威原文**（`.trae/specs/f29-runtime-config/spec.md:200`）：

  > T1（f29 规划组织审查）：T1 已执行 = 警示放行（无 HARD）

- **权威归类**：H-14a `authority_raw=gn004` → 本 claim `authority.kind=gn004`、`authority.actor=gn004`；支持度标签 `asserted`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "CP0b [V] V2 核授权未闭合", "evidence": ".trae/specs/f29-runtime-config/checklist.md:59"}
- {"item": "CP4 [V] V2b 迁移模型/场景穷举冻结 + W4 收口未闭合", "evidence": ".trae/specs/f29-runtime-config/checklist.md:64"}
- {"item": "CP5 W5 端到端 + 双通道未闭合", "evidence": ".trae/specs/f29-runtime-config/checklist.md:65"}
- {"item": "CP6 f29 交付未闭合", "evidence": ".trae/specs/f29-runtime-config/checklist.md:66"}

**H-14b 分类登记的条件 / 残余**

- 11 工作包未开始

**H-14a 登记的闭合证据**

- CP0 f29 四锚齐备 + GN-004 T1 通过 = 已闭合 — `.trae/specs/f29-runtime-config/checklist.md:58`；T1 已执行 = 警示放行；v2 已就地修正

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f29-runtime-config/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f29-runtime-config.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- 无（H-14a 未找到明确相关文档）

## 六、声明块（全文唯一，置于文档顶部）

