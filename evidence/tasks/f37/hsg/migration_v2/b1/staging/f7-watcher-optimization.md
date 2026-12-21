# 任务锚点：f7-watcher-optimization
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f7-watcher-optimization",
      "subject": {
        "kind": "task",
        "id": "f7-watcher-optimization"
      },
      "claim_type": "closure",
      "asserted_status": "暂当 F7 完毕（柱线收束，dev-only 尾桩保留）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g2"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:d913e0998679b5ac3f0494ca7ac279da7e36e2036fd26413f993feadc24090ca",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f7-watcher-optimization/spec.md",
          "hash": "sha256:d801bb37b0379a57b08b4bb35b21ccf1f19d9ae3ec3e9eb285d2ea94f803f5be"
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
        "dependency": "sha256:d801bb37b0379a57b08b4bb35b21ccf1f19d9ae3ec3e9eb285d2ea94f803f5be"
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

- **task 标题**：# F7 支线：watcher 极致优化 Spec
- **来源目录**：`.trae/specs/f7-watcher-optimization`（只读）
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
| `spec.md` | 是 | `.trae/specs/f7-watcher-optimization/spec.md` |
| `topology.md` | 否 | `.trae/specs/f7-watcher-optimization/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f7-watcher-optimization/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f7-watcher-optimization/checklist.md` |
| `note.md` | 否 | `.trae/specs/f7-watcher-optimization/note.md` |
| `ledger/` | 否 | `.trae/specs/f7-watcher-optimization/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md
- 缺失：topology.md、note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f7-watcher-optimization/spec.md`（kind=`file`）— `sha256:d801bb37b0379a57b08b4bb35b21ccf1f19d9ae3ec3e9eb285d2ea94f803f5be`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f7-watcher-optimization/spec.md:126`）：

  > 暂当 F7 完毕（柱线收束，dev-only 尾桩保留）

- **权威原文**（`.trae/specs/f7-watcher-optimization/spec.md:126`）：

  > **人类裁定（2026-09-14 13:3x，R3 环境重启与 OV-1 补修复验之后）**：**暂当 F7 完毕**（柱线收束，dev-only 尾桩保留）

- **权威归类**：H-14a `authority_raw=human` → 本 claim `authority.kind=human`、`authority.actor=human`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "第 3 条「治理链路照常」= 唯一遗留显著项（即 T17 场① 内容）", "evidence": ".trae/specs/f7-watcher-optimization/spec.md:126"}
- {"item": "T17 四场坐签 = 未闭合（不自裁定免签）", "evidence": ".trae/specs/f7-watcher-optimization/tasks.md:139"}
- {"item": "M7 桥活 p95 超 50ms 绿线，人类裁定维持黄档", "evidence": ".trae/specs/f7-watcher-optimization/checklist.md:23"}

**H-14b 分类登记的条件 / 残余**

- status_raw=暂当完毕（约定性收束，非绝对闭合）

**H-14a 登记的闭合证据**

- G-5 机制闭合：模块9 158 / cherry 219 全绿 + GN-004 加强出口审查 CAUTION-PASS 零阻断 — `.trae/specs/f7-watcher-optimization/checklist.md:7`；模块9 158 / cherry 219；CAUTION-PASS
- G-7b 联合活测三段通过 + GN-004 = CAUTION-PASS（无 SOFT_BLOCK） — `.trae/specs/f7-watcher-optimization/tasks.md:195`；段1/段2/段3 通过；GN-004 CAUTION-PASS
- 人工裁定后 1/2/4/5 条已证，V4 = 维持现状 — `.trae/specs/f7-watcher-optimization/spec.md:126`；F7 验收五条中 1/2/4/5 已证；V4 维持现状

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f7-watcher-optimization/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f7-watcher-optimization.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20260906_模块0_F7支线融合定稿v3_watcher极致优化.md`
- `.trae/documents/20260911_模块0_F7协议补口.md`
- `.trae/documents/20260912_模块0_F7G6a压测电池.md`
- `.trae/documents/20260912_模块0_F7G6b红绿对照总表.md`
- `.trae/documents/20260913_模块0_F7G7a机械回归.md`
- `.trae/documents/20260914_模块0_F7G7b联合活测记录.md`

## 六、声明块（全文唯一，置于文档顶部）

