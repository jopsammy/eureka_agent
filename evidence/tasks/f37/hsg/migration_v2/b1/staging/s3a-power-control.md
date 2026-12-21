# 任务锚点：s3a-power-control
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.s3a-power-control",
      "subject": {
        "kind": "task",
        "id": "s3a-power-control"
      },
      "claim_type": "closure",
      "asserted_status": "spec 状态：已闭合（2026-08-21）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g1"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:e93ee6aab4b9ef7ee3b82ae9e4f953edb8a05c5fa019c3711ec2cc8b8f3bae68",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/s3a-power-control/spec.md",
          "hash": "sha256:e95d8855504d745494bec171c053afe11fe1bb661803066fbfd9f6df43ac1dd1"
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
        "dependency": "sha256:e95d8855504d745494bec171c053afe11fe1bb661803066fbfd9f6df43ac1dd1"
      },
      "provenance": "declared",
      "relations": [
        {
          "type": "depends_on",
          "target": "h14.task.s1-activation"
        },
        {
          "type": "depends_on",
          "target": "h14.task.s2-b-delegation"
        },
        {
          "type": "depends_on",
          "target": "h14.task.s2-continuity"
        }
      ]
    }
  ]
}
```

> **状态锚点 / 任务闭合与状态** · `claim_type=closure` · scope=`f37/homura-s-gun` · `status=closed`
>
> 本文件由 **H-14c** 从真实 `.trae` task 四锚与证据**映射**生成（staging，位于 `test_reports/f37/hsg/h14/documents/`）。机器可读声明只存在于顶部唯一的 `anchor-header` 块中；正文仅供人类阅读，不参与声明语义。

- **task 标题**：S3a「拦得住」（权力治理）——施工 spec
- **来源目录**：`.trae/specs/s3a-power-control`（只读）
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
| `spec.md` | 是 | `.trae/specs/s3a-power-control/spec.md` |
| `topology.md` | 否 | `.trae/specs/s3a-power-control/topology.md` |
| `tasks.md` | 是 | `.trae/specs/s3a-power-control/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/s3a-power-control/checklist.md` |
| `note.md` | 否 | `.trae/specs/s3a-power-control/note.md` |
| `ledger/` | 否 | `.trae/specs/s3a-power-control/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md
- 缺失：topology.md、note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/s3a-power-control/spec.md`（kind=`file`）— `sha256:e95d8855504d745494bec171c053afe11fe1bb661803066fbfd9f6df43ac1dd1`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/s3a-power-control/spec.md:33`）：

  > spec 状态：已闭合（2026-08-21）

- **权威原文**（`.trae/specs/s3a-power-control/spec.md:37`）：

  > S3a 于 2026-08-21 正式闭合（Case 1-8 全过 + GN-004 T3 CAUTION-PASS + 人类批准）

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "旧 8 Case 及 U1 日志/红线项保持 [ ]，从未由人类执行（不得据以宣告闭合）", "evidence": ".trae/specs/s3a-power-control/checklist.md:93"}
- {"item": "O-2：模块0 test_sse_kernel_unreachable_returns_500 偶发时序 flaky，登记待根治", "evidence": ".trae/specs/s3a-power-control/checklist.md:106"}
- {"item": "O-6：锚点指纹口径双轨（B1 推导 vs 迁移），登记防漂移语义弱化", "evidence": ".trae/specs/s3a-power-control/checklist.md:107"}

**H-14a 登记的闭合证据**

- GN-004 T3 交付前审查 CAUTION-PASS（含 SB-B 假闭合修正） — `.trae/specs/s3a-power-control/checklist.md:104`；SB-B：S3A-V-RBD-01 假闭合；defaults 3→8 条；@version 1.0.1
- S3a 正式闭合判定权威依据转至 converge-s3a-runtime — `.trae/specs/s3a-power-control/checklist.md:94`；2026-08-21 正式闭合

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/s3a-power-control/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/s3a-power-control.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20260813_S3a_阶段集成验证.md`
- `.trae/documents/20260813_S3a_锚点格式完善.md`
- `.trae/documents/20260813_S3a_U0契约扩展.md`
- `.trae/documents/archive/anchors/spec/04_S3a人类闭合审查指引全文.md`

## 六、声明块（全文唯一，置于文档顶部）

