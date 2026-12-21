# 任务锚点：f36-kernel-independence
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f36-kernel-independence",
      "subject": {
        "kind": "task",
        "id": "f36-kernel-independence"
      },
      "claim_type": "evidence",
      "asserted_status": "W6 集成 / W7 收口未完成，f36 未闭合",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g4"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:15f3dbc93b3f3e25ebdd8c2c50ff893282f3212cfd83ab36cef815ecfe75c8af",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f36-kernel-independence/spec.md",
          "hash": "sha256:b593967b7dc7f3936f6ab6da5929b3a59cba2bc35d8868f2259ab460f356acb6"
        },
        {
          "kind": "file",
          "ref": ".trae/specs/f36-kernel-independence/tasks.md",
          "hash": "sha256:c3cbbac92e20eb1c153e0d941b5f2008ac72b6cb499ce5daf52e0c9e250646eb"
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
        "dependency": "sha256:b593967b7dc7f3936f6ab6da5929b3a59cba2bc35d8868f2259ab460f356acb6"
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

- **task 标题**：# f36 · 核独立看护（停实例不连带杀共享核/桥）· 定形面（spec.md）
- **来源目录**：`.trae/specs/f36-kernel-independence`（只读）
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
| `spec.md` | 是 | `.trae/specs/f36-kernel-independence/spec.md` |
| `topology.md` | 是 | `.trae/specs/f36-kernel-independence/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f36-kernel-independence/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f36-kernel-independence/checklist.md` |
| `note.md` | 是 | `.trae/specs/f36-kernel-independence/note.md` |
| `ledger/` | 是 | `.trae/specs/f36-kernel-independence/ledger/` |

- 已存在：spec.md、topology.md、tasks.md、checklist.md、note.md、ledger/
- 缺失：无

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f36-kernel-independence/spec.md`（kind=`file`）— `sha256:b593967b7dc7f3936f6ab6da5929b3a59cba2bc35d8868f2259ab460f356acb6`
- `.trae/specs/f36-kernel-independence/tasks.md`（kind=`file`）— `sha256:c3cbbac92e20eb1c153e0d941b5f2008ac72b6cb499ce5daf52e0c9e250646eb`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f36-kernel-independence/spec.md:7`）：

  > W6 集成 / W7 收口未完成，f36 未闭合

- **权威原文**（`.trae/specs/f36-kernel-independence/tasks.md:230`）：

  > 人类批准 C-f36-1（f36 设计方案）+ W1-β 独立推进

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "CP-f36-0 B0 设计产出 + 四锚齐 未闭合（待 GN-004 + 人类）", "evidence": ".trae/specs/f36-kernel-independence/checklist.md:109"}
- {"item": "W6 集成 / W7 收口未完成", "evidence": ".trae/specs/f36-kernel-independence/spec.md:7"}
- {"item": "未闭合：GN-004 审查 T3 + W6 集成 + W7 收口 + W1-β 联合收口", "evidence": ".trae/specs/f36-kernel-independence/tasks.md:301"}

**H-14b 分类登记的条件 / 残余**

- W6/W7 未完成

**H-14a 登记的闭合证据**

- B2 的 W2/W8/W3/W4 已完成 — `.trae/specs/f36-kernel-independence/spec.md:7`；W2/W8/W3/W4；W5 真机批有证据
- 人类批准 C-f36-1 设计方案 — `.trae/specs/f36-kernel-independence/tasks.md:26`；2026-10-20；GN-004 T3=警示放行
- D15 并入复审（非 T3）= 警示放行 — `.trae/specs/f36-kernel-independence/note.md:143`；ses_ea875bdc9ffecpe222IFHwZKMb

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f36-kernel-independence/spec.md`；`.trae/specs/f36-kernel-independence/tasks.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f36-kernel-independence.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261020_模块0_f36_B2实现批.md`
- `.trae/documents/20261020_模块0_f36决策呈裁说明.md`
- `.trae/documents/20261020_模块0_f36裁定回执与D15说明.md`
- `.trae/documents/20261021_模块0_f36_W5与核构建部署.md`
- `.trae/documents/20261021_模块0_f36_W5b_B2-0与全证据.md`
- `.trae/documents/20261024_模块0_f36_W6W7集成收口.md`
- `.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md`

## 六、声明块（全文唯一，置于文档顶部）

