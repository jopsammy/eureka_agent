# 任务锚点：f8-delegation-presentation
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f8-delegation-presentation",
      "subject": {
        "kind": "task",
        "id": "f8-delegation-presentation"
      },
      "claim_type": "closure",
      "asserted_status": "**有条件闭合**（依 `current-note.md` 判「f8 有条件闭合」）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g2"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:79639bf80337f68dcec1c4ea34b8befbae0044007205991b6598be47eaeb2891",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f8-delegation-presentation/spec.md",
          "hash": "sha256:75f6b51b48b313554ff9b8aa81a275af8a099b1ea5a7afeb350baf1936ec6816"
        },
        {
          "kind": "file",
          "ref": ".trae/specs/f8-delegation-presentation/tasks.md",
          "hash": "sha256:0d88defedd17cfdffaf14b5fb099d4c3c62989a042fcaf5385841195988c0017"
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
        "dependency": "sha256:75f6b51b48b313554ff9b8aa81a275af8a099b1ea5a7afeb350baf1936ec6816"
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

- **task 标题**：# f8 委派呈现重构 —— 计划（spec）
- **来源目录**：`.trae/specs/f8-delegation-presentation`（只读）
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
| `spec.md` | 是 | `.trae/specs/f8-delegation-presentation/spec.md` |
| `topology.md` | 否 | `.trae/specs/f8-delegation-presentation/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f8-delegation-presentation/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f8-delegation-presentation/checklist.md` |
| `note.md` | 否 | `.trae/specs/f8-delegation-presentation/note.md` |
| `ledger/` | 否 | `.trae/specs/f8-delegation-presentation/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md
- 缺失：topology.md、note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f8-delegation-presentation/spec.md`（kind=`file`）— `sha256:75f6b51b48b313554ff9b8aa81a275af8a099b1ea5a7afeb350baf1936ec6816`
- `.trae/specs/f8-delegation-presentation/tasks.md`（kind=`file`）— `sha256:0d88defedd17cfdffaf14b5fb099d4c3c62989a042fcaf5385841195988c0017`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f8-delegation-presentation/spec.md:90`）：

  > **有条件闭合**（依 `current-note.md` 判「f8 有条件闭合」）

- **权威原文**（`.trae/specs/f8-delegation-presentation/tasks.md:91`）：

  > GN-004 交付前审查结论（2026-09-14 20:xx）—— CAUTION-PASS，无 `[SOFT_BLOCK]`

- **权威归类**：H-14a `authority_raw=gn004` → 本 claim `authority.kind=gn004`、`authority.actor=gn004`；支持度标签 `asserted`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "端到端活测未复验（含红线 R6 真实内核 HTTP）——当前不可判定", "evidence": ".trae/specs/f8-delegation-presentation/spec.md:103"}
- {"item": "s0402 闸门 2/3 未跑", "evidence": ".trae/specs/f8-delegation-presentation/checklist.md:53"}
- {"item": "O-1 完整性信号（审查起始态≠定稿态）待人类裁定", "evidence": ".trae/specs/f8-delegation-presentation/spec.md:108"}

**H-14b 分类登记的条件 / 残余**

- 同目录状态不一致（spec 有条件闭合 / frontmatter 已实现待活测 / checklist 规划中）
- 端到端活测未复验=当前不可判定

**H-14a 登记的闭合证据**

- 代码与用例资产已交付，权威 project renderer-browser 18 文件 / 134 passed / 0 failed — `.trae/specs/f8-delegation-presentation/spec.md:90`；18 文件 / 134 passed / 0 failed
- GN-004 独立审查 3 次均 CAUTION-PASS，含消融承重与 SHA256 还原核验 — `.trae/specs/f8-delegation-presentation/spec.md:89`；3 次 CAUTION-PASS
- ToolBlockGroup SUBAGENT 死码已删除 + 退休用例（人类裁定 2026-09-14） — `.trae/specs/f8-delegation-presentation/spec.md:107`；本项闭合

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f8-delegation-presentation/spec.md`；`.trae/specs/f8-delegation-presentation/tasks.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f8-delegation-presentation.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20260914_模块0_治理子会话不显现排查.md`
- `.trae/documents/20260914_模块8_折叠组吞委派块修复.md`
- `.trae/documents/20260914_模块8_委派归属键贯通.md`
- `.trae/documents/20260914_模块8_委派组呈现.md`
- `.trae/documents/20260914_模块8_委派三态显式.md`
- `.trae/documents/20260914_模块8_委派对抗用例资产.md`
- `.trae/documents/20260914_模块8_委派流程幂等收口.md`

## 六、声明块（全文唯一，置于文档顶部）

