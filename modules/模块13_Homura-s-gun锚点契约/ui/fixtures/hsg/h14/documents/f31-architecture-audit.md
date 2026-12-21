# 任务锚点：f31-architecture-audit
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f31-architecture-audit",
      "subject": {
        "kind": "task",
        "id": "f31-architecture-audit"
      },
      "claim_type": "closure",
      "asserted_status": "四锚 + note：已闭合（审计范围；2026-10-21 人类终裁）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g4"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:978ab205f1a30ed951bc551f9c374e6bb82ff310ead9479b269b5152cb0f7206",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f31-architecture-audit/note.md",
          "hash": "sha256:62c3b9a125c6a6134a38ea2157264d5710de48cc3b57b7383c99effdcc8fcb07"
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
        "dependency": "sha256:62c3b9a125c6a6134a38ea2157264d5710de48cc3b57b7383c99effdcc8fcb07"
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

- **task 标题**：# f31 架构审计与清理 · 定形面（spec.md）——Eureka Agent
- **来源目录**：`.trae/specs/f31-architecture-audit`（只读）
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
| `spec.md` | 是 | `.trae/specs/f31-architecture-audit/spec.md` |
| `topology.md` | 是 | `.trae/specs/f31-architecture-audit/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f31-architecture-audit/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f31-architecture-audit/checklist.md` |
| `note.md` | 是 | `.trae/specs/f31-architecture-audit/note.md` |
| `ledger/` | 是 | `.trae/specs/f31-architecture-audit/ledger/` |

- 已存在：spec.md、topology.md、tasks.md、checklist.md、note.md、ledger/
- 缺失：无

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f31-architecture-audit/note.md`（kind=`file`）— `sha256:cbef902bf483ea5ea9c56adf3b7d036b76bc3f58294de5e7bfec67442d15ed9c`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f31-architecture-audit/note.md:47`）：

  > 四锚 + note：已闭合（审计范围；2026-10-21 人类终裁）

- **权威原文**（`.trae/specs/f31-architecture-audit/note.md:17`）：

  > M4 确认（审计闭合 = C-f31-1~8；残余 = 执行期清理 / D3 agent 行·UI 门 / P1 67 项执行 / F4 已验证 / 3 探针已执行）

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "收口后残余：执行期清理 / D3 agent 行·UI 门 / P1 67 项执行 / F4 已验证部署（均不并入审计闭合）", "evidence": ".trae/specs/f31-architecture-audit/checklist.md:124"}

**H-14b 分类登记的条件 / 残余**

- 审计闭合；P1 67 项执行残余另账

**H-14a 登记的闭合证据**

- CP-f31-final 交付前 = 已闭合（审计范围） — `.trae/specs/f31-architecture-audit/checklist.md:124`；C-f31-1~8 全满足；GN-004 T3 = 警示放行；2026-10-21 人类终裁
- GN-004 T2 = 警示放行（CP-f31-1） — `.trae/specs/f31-architecture-audit/checklist.md:122`；ses_eb19fe2b5ffeh9aspy72p0CH5v
- C-03 双通道 = 已闭合（审计范围） — `.trae/specs/f31-architecture-audit/checklist.md:195`；16/16 + 反证 9 + 检测器 1；S14=216/67/7/142/0

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f31-architecture-audit/note.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f31-architecture-audit.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261017_模块0_S5W1波次启动.md`
- `.trae/documents/20261018_模块0_S5W1波次续推.md`
- `.trae/documents/20261018_模块0_cherry引导切除.md`
- `.trae/documents/20261019_模块0_dev争用扫描与策略层清除.md`

## 六、声明块（全文唯一，置于文档顶部）

