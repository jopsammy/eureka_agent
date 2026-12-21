# 任务锚点：f26-mode-switch-system
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f26-mode-switch-system",
      "subject": {
        "kind": "task",
        "id": "f26-mode-switch-system"
      },
      "claim_type": "evidence",
      "asserted_status": "**未闭合**（规划期；WP0~WP8 全部「未开始」；下一断面 = WP0 契约冻结核查 + [V] V3 门）。三值标记：`未闭合`。",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g3"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:128132285fb401e2797e2891a236be1dd6101f54baed8a7a0bede403213e6918",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f26-mode-switch-system/spec.md",
          "hash": "sha256:6650f4bc1f90d7baf620eac4abd7a6515ba34ac6e3b6bb7ebe227067a8e081e7"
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
        "dependency": "sha256:6650f4bc1f90d7baf620eac4abd7a6515ba34ac6e3b6bb7ebe227067a8e081e7"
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

- **task 标题**：f26 · 模式与启闭体系 —— 定形面（spec.md）
- **来源目录**：`.trae/specs/f26-mode-switch-system`（只读）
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
| `spec.md` | 是 | `.trae/specs/f26-mode-switch-system/spec.md` |
| `topology.md` | 是 | `.trae/specs/f26-mode-switch-system/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f26-mode-switch-system/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f26-mode-switch-system/checklist.md` |
| `note.md` | 是 | `.trae/specs/f26-mode-switch-system/note.md` |
| `ledger/` | 否 | `.trae/specs/f26-mode-switch-system/ledger/` |

- 已存在：spec.md、topology.md、tasks.md、checklist.md、note.md
- 缺失：ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f26-mode-switch-system/spec.md`（kind=`file`）— `sha256:86a5be1f6f746e789c48ea5098bcdd291d42779ff794060b322fab05db88fa7b`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f26-mode-switch-system/spec.md:216`）：

  > **未闭合**（规划期；WP0~WP8 全部「未开始」；下一断面 = WP0 契约冻结核查 + [V] V3 门）。三值标记：`未闭合`。

- **权威原文**（`.trae/specs/f26-mode-switch-system/spec.md:208`）：

  > T1（本 spec 计划审查）：**T1 已执行 = 警示放行（无 HARD）**

- **权威归类**：H-14a `authority_raw=gn004` → 本 claim `authority.kind=gn004`、`authority.actor=gn004`；支持度标签 `asserted`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "WP0~WP8 全部未开始；下一断面 = WP0 契约冻结核查 + [V] V3 门", "evidence": ".trae/specs/f26-mode-switch-system/note.md:105"}
- {"item": "U1 U7 契约字段在现行 U3/U6 是否有对位实现（S3 缺口风险）", "evidence": ".trae/specs/f26-mode-switch-system/note.md:78"}
- {"item": "U6 `[V] V3` 未裁决（规划期）；执行期 WP0 后拉起", "evidence": ".trae/specs/f26-mode-switch-system/note.md:83"}
- {"item": "CP1~CP6 均 = 未闭合（契约冻结 / U7 核心 / 档位贯通 / 启闭贯通 / 收口一致性 / 交付前 T3 + 人类坐签）", "evidence": ".trae/specs/f26-mode-switch-system/checklist.md:69"}

**H-14b 分类登记的条件 / 残余**

- WP0~WP8 全部未开始

**H-14a 登记的闭合证据**

- CP0（四锚齐备 + GN-004 T1）已闭合（v5 复审亦 = 警示放行） — `.trae/specs/f26-mode-switch-system/checklist.md:68`；T1 警示放行 2026-10-15；v5 复审 2026-10-16 亦警示放行

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f26-mode-switch-system/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f26-mode-switch-system.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261018_模块0_S5W1波次续推.md`
- `.trae/documents/20261020_模块0_W1待裁与拓扑调整.md`
- `.trae/documents/20261020_模块0_W1待裁清单.md`
- `.trae/documents/20261020_模块0_W1拓扑复核与并行调优.md`
- `.trae/documents/20261021_模块0_W1终裁说明.md`

## 六、声明块（全文唯一，置于文档顶部）

