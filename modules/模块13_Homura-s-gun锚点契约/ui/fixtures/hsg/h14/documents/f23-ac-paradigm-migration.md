# 任务锚点：f23-ac-paradigm-migration
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f23-ac-paradigm-migration",
      "subject": {
        "kind": "task",
        "id": "f23-ac-paradigm-migration"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合（2026-10-17 人类批准「批准F23正式闭合」）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g3"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:d2ba9cd2fef46f64a8fc4b049ed6b4b523b5e442704792a3bb2ff645acb4df07",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f23-ac-paradigm-migration/spec.md",
          "hash": "sha256:1a169ca46090e283967e393997178d8d1188bca6e26682f719ea96b1245551e4"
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
        "dependency": "sha256:1a169ca46090e283967e393997178d8d1188bca6e26682f719ea96b1245551e4"
      },
      "provenance": "declared",
      "relations": []
    }
  ]
}
```

> **结构锚点 / 契约与架构** · `claim_type=closure` · scope=`f37/homura-s-gun` · `status=closed`
>
> 本文件由 **H-14c** 从真实 `.trae` task 四锚与证据**映射**生成（staging，位于 `test_reports/f37/hsg/h14/documents/`）。机器可读声明只存在于顶部唯一的 `anchor-header` 块中；正文仅供人类阅读，不参与声明语义。

- **task 标题**：f23 · AC 范式全谱融汇迁移 · 定形面（spec.md）
- **来源目录**：`.trae/specs/f23-ac-paradigm-migration`（只读）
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
| `spec.md` | 是 | `.trae/specs/f23-ac-paradigm-migration/spec.md` |
| `topology.md` | 是 | `.trae/specs/f23-ac-paradigm-migration/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f23-ac-paradigm-migration/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f23-ac-paradigm-migration/checklist.md` |
| `note.md` | 是 | `.trae/specs/f23-ac-paradigm-migration/note.md` |
| `ledger/` | 是 | `.trae/specs/f23-ac-paradigm-migration/ledger/` |

- 已存在：spec.md、topology.md、tasks.md、checklist.md、note.md、ledger/
- 缺失：无

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f23-ac-paradigm-migration/spec.md`（kind=`file`）— `sha256:1a169ca46090e283967e393997178d8d1188bca6e26682f719ea96b1245551e4`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f23-ac-paradigm-migration/spec.md:189`）：

  > 已闭合（2026-10-17 人类批准「批准F23正式闭合」）

- **权威原文**（`.trae/specs/f23-ac-paradigm-migration/spec.md:189`）：

  > 已闭合（2026-10-17 人类批准「批准F23正式闭合」）

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "下波次合并修复：内核侧·拒绝后唤醒滞留 / U0 桥接·u6.resolve comment 优先", "evidence": ".trae/specs/f23-ac-paradigm-migration/ledger/closure_20261017.md:36"}
- {"item": "契约 pyi（U0 回传载荷 MINOR）：submission f23-e5b3-u0-question-reply-minor-20261017 待人类批准 → Geass 落盘", "evidence": ".trae/specs/f23-ac-paradigm-migration/ledger/closure_20261017.md:37"}
- {"item": "4c DOM 环：dev 重启后 UI 活测可覆盖（MDLT API 链已 PASS 16/16）", "evidence": ".trae/specs/f23-ac-paradigm-migration/ledger/closure_20261017.md:38"}
- {"item": "其余残留清册 = current-note 七字段④ 指针（E4 未覆盖 3 项 / GN-004 未独立验证项等）", "evidence": ".trae/specs/f23-ac-paradigm-migration/ledger/closure_20261017.md:39"}

**H-14b 分类登记的条件 / 残余**

- 多轮重开：10-17 闭合 → 10-18 重开更正 → 10-18 批准批核再闭合

**H-14a 登记的闭合证据**

- 人类闭合裁决原文 — `.trae/specs/f23-ac-paradigm-migration/ledger/closure_20261017.md:3`；2026-10-17
- C-f23-1~9 达成状态逐条 ✓ — `.trae/specs/f23-ac-paradigm-migration/ledger/closure_20261017.md:12`；27 verdict；rules 双本收敛；skills 16 活性；GN-004 警示放行 + 复审通过
- GN-004 审查链：T3 警示放行 → 处置 → 小复审 = 通过 — `.trae/specs/f23-ac-paradigm-migration/ledger/closure_20261017.md:13`；ses_eb7f2e6e4ffemd5vMrtKP2v4rw / ses_eb726fbbfffe8q7Hojtm29ZAfR
- E6/E6b 重开更正双批闭合（人类批准「批准批核」） — `.trae/specs/f23-ac-paradigm-migration/checklist.md:148`；E6 通道 A GREEN 23/23 + RED 4/4；通道 B 三案 PASS；E6-9 GN-004 警示放行

## 五、关系

- `part_of`：`structural` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f23-ac-paradigm-migration/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f23-ac-paradigm-migration.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261018_模块0_F23S0S1三件转化更正.md`
- `.trae/documents/20261017_模块0_U0契约回传载荷扩展.md`
- `.trae/documents/20261017_模块6_U6填空通道修复.md`

## 六、声明块（全文唯一，置于文档顶部）

