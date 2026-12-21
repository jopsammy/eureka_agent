# 任务锚点：f21-ide-workbench
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f21-ide-workbench",
      "subject": {
        "kind": "task",
        "id": "f21-ide-workbench"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合（2026-10-12 人类批准「F21批准闭合」）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g3"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:f3c74f187536845b29c71745ba696cdf6a83e3d8f681d741bea358fc2f94b76a",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/documents/archive/anchors/branches/f21-ide-workbench/spec.md",
          "hash": "sha256:e5c8795068fcfa912d399b41a7de462f903e4085231ae70777af220db499e47c"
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
        "dependency": "sha256:e5c8795068fcfa912d399b41a7de462f903e4085231ae70777af220db499e47c"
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

- **task 标题**：（已冷藏）f21-ide-workbench / spec.md
- **来源目录**：`.trae/specs/f21-ide-workbench`（只读）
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
| `spec.md` | 是 | `.trae/specs/f21-ide-workbench/spec.md` |
| `topology.md` | 否 | `.trae/specs/f21-ide-workbench/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f21-ide-workbench/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f21-ide-workbench/checklist.md` |
| `note.md` | 是 | `.trae/specs/f21-ide-workbench/note.md` |
| `ledger/` | 否 | `.trae/specs/f21-ide-workbench/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md、note.md
- 缺失：topology.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/documents/archive/anchors/branches/f21-ide-workbench/spec.md`（kind=`file`）— `sha256:e5c8795068fcfa912d399b41a7de462f903e4085231ae70777af220db499e47c`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/documents/archive/anchors/branches/f21-ide-workbench/spec.md:8`）：

  > 已闭合（2026-10-12 人类批准「F21批准闭合」）

- **权威原文**（`.trae/documents/archive/anchors/branches/f21-ide-workbench/spec.md:8`）：

  > 已闭合（2026-10-12 人类批准「F21批准闭合」）

- **权威归类**：H-14a `authority_raw=human` → 本 claim `authority.kind=human`、`authority.actor=human`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "未闭合（残余·非阻塞）：legacy grep 面 maxfs 未接线；J2 live 观察；C-2 丢帧链端到端未联调；sseRejected 0→70 未归因；冷首会话一次性预热 +37.9s 观察；c3 时间不确定度；r15bc:258 环境 flake；J1 治理尾链完整场景待观察", "evidence": ".trae/documents/archive/anchors/branches/f21-ide-workbench/note.md:288"}

**H-14b 分类登记的条件 / 残余**

- 冷蔵桩：权威取 archive

**H-14a 登记的闭合证据**

- 交接状态 = 已闭合（2026-10-12 人类批准），附全量回归证据 — `.trae/documents/archive/anchors/branches/f21-ide-workbench/note.md:285`；main 622/0（复跑）；browser 464；jsdom 171+206；m8 339；typecheck rc=0
- GN-004 R18 警示放行（无 [SOFT_BLOCK]） — `.trae/documents/archive/anchors/branches/f21-ide-workbench/note.md:285`；F21:R18:batch-gn004-01
- 终态数字链（R.0~R18 全链收口全绿） — `.trae/documents/archive/anchors/branches/f21-ide-workbench/spec.md:16`；main 622/0 / browser 464 / dist 28 件 F0BEE019

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/documents/archive/anchors/branches/f21-ide-workbench/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f21-ide-workbench.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261012_模块0_F21支线闭合登记.md`
- `.trae/documents/20261006_模块0_F21收口通道Bsubagent台账.md`
- `.trae/documents/20261007_模块0_F21四轮不通过问题登记与R9策略.md`
- `.trae/documents/20261008_模块0_F21五轮不通过问题登记与R10策略.md`
- `.trae/documents/20261012_模块0_F21R17批执行汇报.md`
- `.trae/documents/20261012_模块0_F21R18批执行汇报.md`

## 六、声明块（全文唯一，置于文档顶部）

