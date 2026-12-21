# 任务锚点：f24-dual-channel-suite
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f24-dual-channel-suite",
      "subject": {
        "kind": "task",
        "id": "f24-dual-channel-suite"
      },
      "claim_type": "closure",
      "asserted_status": "条件闭合（2026-10-21 人类终裁）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g3"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:dd9f11abb2d90ed53ad3319d69da9e299955f3c19bb23735f117c3bd794c396e",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f24-dual-channel-suite/spec.md",
          "hash": "sha256:c6d8193c565b1847aa30bbec7cdc218925e41da5c82c6341f0d3429202e668f7"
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
        "dependency": "sha256:c6d8193c565b1847aa30bbec7cdc218925e41da5c82c6341f0d3429202e668f7"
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

- **task 标题**：f24 · 全局双通道测试套装 + 全工程语义映射表 · 定形面（spec.md）
- **来源目录**：`.trae/specs/f24-dual-channel-suite`（只读）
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
| `spec.md` | 是 | `.trae/specs/f24-dual-channel-suite/spec.md` |
| `topology.md` | 是 | `.trae/specs/f24-dual-channel-suite/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f24-dual-channel-suite/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f24-dual-channel-suite/checklist.md` |
| `note.md` | 是 | `.trae/specs/f24-dual-channel-suite/note.md` |
| `ledger/` | 是 | `.trae/specs/f24-dual-channel-suite/ledger/` |

- 已存在：spec.md、topology.md、tasks.md、checklist.md、note.md、ledger/
- 缺失：无

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f24-dual-channel-suite/spec.md`（kind=`file`）— `sha256:c6d8193c565b1847aa30bbec7cdc218925e41da5c82c6341f0d3429202e668f7`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f24-dual-channel-suite/spec.md:248`）：

  > 条件闭合（2026-10-21 人类终裁）

- **权威原文**（`.trae/specs/f24-dual-channel-suite/spec.md:248`）：

  > 交接状态：**条件闭合（2026-10-21 人类终裁）**。**T1 = 警示放行（v3）；T2 = 警示放行（CP-f24-1，三项已按 T-2 关闭）；T3 = 五审警示放行 + SB-A′ 知悉**

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "残余挂账 = B-07b / G2 UI / P5 R3/R5/R9；不得宣称分发基线最终冻结", "evidence": ".trae/specs/f24-dual-channel-suite/note.md:57"}
- {"item": "C-f24-3 执行面 28/136（E2 undecidable + 108 条（102 unexecuted + 5 undecidable_restricted + 1 uncovered_new_path））", "evidence": ".trae/specs/f24-dual-channel-suite/note.md:107"}
- {"item": "G2 PinnedTodoPanel UI 环待核（候选根因 TodoWrite/todowrite 大小写）；不判产品红", "evidence": ".trae/specs/f24-dual-channel-suite/note.md:109"}

**H-14b 分类登记的条件 / 残余**

- 条件闭合：残余 B-07b / G2 UI / P5 R3/R5/R9；不得宣称分发基线最终冻结

**H-14a 登记的闭合证据**

- 检查点 CP-f24-0/1/2/final 状态（已闭合 / 条件闭合） — `.trae/specs/f24-dual-channel-suite/tasks.md:44`；CP-f24-0 已闭合；CP-f24-1 已闭合；CP-f24-2 已闭合；CP-f24-3 条件闭合；CP-f24-final 已闭合（条件闭合）
- 收口批实测数字（C-f24-1~8 双向覆盖） — `.trae/specs/f24-dual-channel-suite/spec.md:249`；M-05 153/153；A 覆盖 66/66；L1-g 81 文件/5 组；m9 35 命令 0 red；L5 SI 替代绿；B-07a 12 pass；R-05 条件通过
- GN-004 T3 五审警示放行 + SB-A′ 知悉；S-1~S-4 已修正 — `.trae/specs/f24-dual-channel-suite/checklist.md:16`；T3 五审警示放行；task_id 当前不可判定（spec.md:239）
- R-04 AGENTS 变更请求已批准并落地（AGENTS v39） — `.trae/specs/f24-dual-channel-suite/ledger/agents_change_request.md:5`；V-f24-1，2026-10-21；s0401 + 人类批准

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f24-dual-channel-suite/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f24-dual-channel-suite.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261021_模块0_R04_AGENTS测试口径落地.md`
- `.trae/documents/20261021_模块0_W1终裁说明.md`
- `.trae/documents/20261020_模块0_W1拓扑复核与并行调优.md`
- `.trae/documents/20261020_模块0_P5_GN004复审阻断修复.md`
- `.trae/documents/20261020_模块0_P5解离判定裁定说明.md`
- `.trae/documents/20261020_模块0_委派语义层漏判复盘.md`
- `.trae/documents/20261018_模块0_f24B类测试资产同步批.md`
- `.trae/documents/20261018_模块4_FV2_unknown_running_s0601草案.md`
- `.trae/documents/20261017_模块0_S5W1波次启动.md`
- `.trae/documents/20261018_模块0_S5W1波次续推.md`

## 六、声明块（全文唯一，置于文档顶部）

