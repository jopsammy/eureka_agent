# 任务锚点：f20-abort-and-subagent-tooling
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f20-abort-and-subagent-tooling",
      "subject": {
        "kind": "task",
        "id": "f20-abort-and-subagent-tooling"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合（2026-10-10 人类批准闭合〔含协同〕）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g3"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:e98e9c8fe1739b029ac6b8e0b7867672b7601dcfd4e74ae7a53a78ae386f7302",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/documents/archive/anchors/branches/f20-abort-and-subagent-tooling/spec.md",
          "hash": "sha256:63eea43bdcb5dfdb8e24f44ef031d4b1430dc9b15bb5d3dacf786a6007f02721"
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
        "dependency": "sha256:63eea43bdcb5dfdb8e24f44ef031d4b1430dc9b15bb5d3dacf786a6007f02721"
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

- **task 标题**：（已冷藏）f20-abort-and-subagent-tooling / spec.md
- **来源目录**：`.trae/specs/f20-abort-and-subagent-tooling`（只读）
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
| `spec.md` | 是 | `.trae/specs/f20-abort-and-subagent-tooling/spec.md` |
| `topology.md` | 否 | `.trae/specs/f20-abort-and-subagent-tooling/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f20-abort-and-subagent-tooling/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f20-abort-and-subagent-tooling/checklist.md` |
| `note.md` | 是 | `.trae/specs/f20-abort-and-subagent-tooling/note.md` |
| `ledger/` | 否 | `.trae/specs/f20-abort-and-subagent-tooling/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md、note.md
- 缺失：topology.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/documents/archive/anchors/branches/f20-abort-and-subagent-tooling/spec.md`（kind=`file`）— `sha256:63eea43bdcb5dfdb8e24f44ef031d4b1430dc9b15bb5d3dacf786a6007f02721`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/documents/archive/anchors/branches/f20-abort-and-subagent-tooling/spec.md:7`）：

  > 已闭合（2026-10-10 人类批准闭合〔含协同〕）

- **权威原文**（`.trae/documents/archive/anchors/branches/f20-abort-and-subagent-tooling/spec.md:7`）：

  > 已闭合（2026-10-10 人类批准闭合〔含协同〕）

- **权威归类**：H-14a `authority_raw=human` → 本 claim `authority.kind=human`、`authority.actor=human`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "残余 = FV-2 活账 / C2b 边界拍 / 冷却粒度 / 未跑面 + F2 等", "evidence": ".trae/documents/archive/anchors/branches/f20-abort-and-subagent-tooling/spec.md:7"}
- {"item": "U0 测试债 2 例（既有）；st1 尾批可失；半开写侧确认时机后移 ≤心跳", "evidence": ".trae/documents/archive/anchors/branches/f20-abort-and-subagent-tooling/note.md:535"}

**H-14b 分类登记的条件 / 残余**

- 冷蔵桩：权威取 archive

**H-14a 登记的闭合证据**

- 支线闭合（人类批准，含协同） — `.trae/documents/archive/anchors/branches/f20-abort-and-subagent-tooling/spec.md:7`；2026-10-10 人类批准；GL 条件绿（达标域 = 暖态 ∧ push-on ∧ p50 ∧ 停止子≤3）
- G1（t_conv ≤2s）= 条件绿（口径经 GN-004 OBS-2 更正） — `.trae/documents/archive/anchors/branches/f20-abort-and-subagent-tooling/note.md:509`；G1 = 条件绿
- GN-004 B6-5 收口独立审查 = 警示放行（无 [SOFT_BLOCK]） — `.trae/documents/archive/anchors/branches/f20-abort-and-subagent-tooling/note.md:543`；task_id ses_edadca6ffffeJTkT2QRUkDYUVX

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/documents/archive/anchors/branches/f20-abort-and-subagent-tooling/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f20-abort-and-subagent-tooling.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261005_模块0_F20支线开工与二次规划.md`
- `.trae/documents/20261005_模块0_F20E1E2停止链路修复.md`
- `.trae/documents/20261005_模块0_F20E3治理族能力平齐裁决.md`
- `.trae/documents/20261008_模块0_F20B6治理停重试与cause落盘.md`
- `.trae/documents/20261008_模块0_F20F21_桥容量与停止链收敛协同.md`
- `.trae/documents/20261012_模块0_F20基线静默停止键修复批.md`
- `.trae/documents/20261013_模块0_F20UNKNOWN栖息不达本质调查.md`
- `.trae/documents/20261013_模块0_F20批4主进程修复批.md`

## 六、声明块（全文唯一，置于文档顶部）

