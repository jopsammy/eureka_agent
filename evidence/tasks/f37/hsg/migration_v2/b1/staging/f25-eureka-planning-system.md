# 任务锚点：f25-eureka-planning-system
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f25-eureka-planning-system",
      "subject": {
        "kind": "task",
        "id": "f25-eureka-planning-system"
      },
      "claim_type": "evidence",
      "asserted_status": "三值：四锚 = `未闭合`（v2 已修正）。",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g3"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:61222bf10970e67dcf446ba54b2d5f8fb3c9f75fcb274b07770c1347df82a1da",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f25-eureka-planning-system/spec.md",
          "hash": "sha256:babfee1609c06d437890be6b81f1a88e523e39a9ab1aa9534ccafc15afaa4b15"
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
        "dependency": "sha256:babfee1609c06d437890be6b81f1a88e523e39a9ab1aa9534ccafc15afaa4b15"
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

- **task 标题**：f25 · eureka 产品侧规划体系 · 定形面（spec.md）
- **来源目录**：`.trae/specs/f25-eureka-planning-system`（只读）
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
| `spec.md` | 是 | `.trae/specs/f25-eureka-planning-system/spec.md` |
| `topology.md` | 是 | `.trae/specs/f25-eureka-planning-system/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f25-eureka-planning-system/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f25-eureka-planning-system/checklist.md` |
| `note.md` | 是 | `.trae/specs/f25-eureka-planning-system/note.md` |
| `ledger/` | 否 | `.trae/specs/f25-eureka-planning-system/ledger/` |

- 已存在：spec.md、topology.md、tasks.md、checklist.md、note.md
- 缺失：ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f25-eureka-planning-system/spec.md`（kind=`file`）— `sha256:d88d142970fad671fe3064c20c6b3488586e05a5af292f5a67f78111a8936169`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f25-eureka-planning-system/spec.md:202`）：

  > 三值：四锚 = `未闭合`（v2 已修正）。

- **权威原文**（`.trae/specs/f25-eureka-planning-system/spec.md:202`）：

  > T1 已执行 = 警示放行，无 HARD

- **权威归类**：H-14a `authority_raw=gn004` → 本 claim `authority.kind=gn004`、`authority.actor=gn004`；支持度标签 `asserted`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "12 工作包（P1-3/T1-3/H1-3/C1/I1-2）= 未开始；V4 语义冻结 = 未开始", "evidence": ".trae/specs/f25-eureka-planning-system/note.md:33"}
- {"item": "V4 语义冻结：kongming-spec-forge / gn004-eurekaspec-review 语义与命名待人类定稿（暂名）", "evidence": ".trae/specs/f25-eureka-planning-system/note.md:38"}
- {"item": "CP1 / CP1·对账 / CP2 / CP3 / CP4 / CP5 / CP6 均 = 未闭合", "evidence": ".trae/specs/f25-eureka-planning-system/checklist.md:64"}
- {"item": "CP6 交付 = 未闭合（FC1–FC12 全满足 + 活测清单 + note 未达成）", "evidence": ".trae/specs/f25-eureka-planning-system/checklist.md:70"}

**H-14b 分类登记的条件 / 残余**

- 12 工作包未开始

**H-14a 登记的闭合证据**

- CP0（四锚齐备 + GN-004 T1）已闭合 — `.trae/specs/f25-eureka-planning-system/checklist.md:63`；T1 = 警示放行（无 HARD）；v2 警示项已就地修正

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f25-eureka-planning-system/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f25-eureka-planning-system.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261018_模块0_F23S0S1三件转化更正.md`
- `.trae/documents/20261020_模块0_W1待裁与拓扑调整.md`
- `.trae/documents/20261020_模块0_W1待裁清单.md`
- `.trae/documents/20261020_模块0_W1拓扑复核与并行调优.md`
- `.trae/documents/20261021_模块0_W1终裁说明.md`

## 六、声明块（全文唯一，置于文档顶部）

