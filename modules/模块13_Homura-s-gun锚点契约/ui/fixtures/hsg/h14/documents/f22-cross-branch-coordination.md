# 任务锚点：f22-cross-branch-coordination
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f22-cross-branch-coordination",
      "subject": {
        "kind": "task",
        "id": "f22-cross-branch-coordination"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合（2026-10-08 人类闭合裁决：暂无法证伪 + 基本行为纪律符合基本意图",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g3"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:b212a1f754adc66dcb191b9d4abc66becc954f72fd247c970ab1905f77723516",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/documents/archive/anchors/branches/f22-cross-branch-coordination/spec.md",
          "hash": "sha256:124b3486f5c8948d1f4bffe4d89a9d09f16beb014b8d4e1d41707a2280cdcb26"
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
        "dependency": "sha256:124b3486f5c8948d1f4bffe4d89a9d09f16beb014b8d4e1d41707a2280cdcb26"
      },
      "provenance": "declared",
      "relations": []
    }
  ]
}
```

> **工艺锚点 / 方法与实践案例** · `claim_type=closure` · scope=`f37/homura-s-gun` · `status=closed`
>
> 本文件由 **H-14c** 从真实 `.trae` task 四锚与证据**映射**生成（staging，位于 `test_reports/f37/hsg/h14/documents/`）。机器可读声明只存在于顶部唯一的 `anchor-header` 块中；正文仅供人类阅读，不参与声明语义。

- **task 标题**：（已冷藏）f22-cross-branch-coordination / spec.md
- **来源目录**：`.trae/specs/f22-cross-branch-coordination`（只读）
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
| `spec.md` | 是 | `.trae/specs/f22-cross-branch-coordination/spec.md` |
| `topology.md` | 否 | `.trae/specs/f22-cross-branch-coordination/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f22-cross-branch-coordination/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f22-cross-branch-coordination/checklist.md` |
| `note.md` | 是 | `.trae/specs/f22-cross-branch-coordination/note.md` |
| `ledger/` | 否 | `.trae/specs/f22-cross-branch-coordination/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md、note.md
- 缺失：topology.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/documents/archive/anchors/branches/f22-cross-branch-coordination/spec.md`（kind=`file`）— `sha256:124b3486f5c8948d1f4bffe4d89a9d09f16beb014b8d4e1d41707a2280cdcb26`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/documents/archive/anchors/branches/f22-cross-branch-coordination/spec.md:8`）：

  > 已闭合（2026-10-08 人类闭合裁决：暂无法证伪 + 基本行为纪律符合基本意图

- **权威原文**（`.trae/documents/archive/anchors/branches/f22-cross-branch-coordination/spec.md:8`）：

  > 已闭合（2026-10-08 人类闭合裁决：暂无法证伪 + 基本行为纪律符合基本意图；分级 = 行为面初步达成 / 传染性未验证·携带 → HISTORY.md

- **权威归类**：H-14a `authority_raw=human` → 本 claim `authority.kind=human`、`authority.actor=human`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "闭合时挂起/残留登记（不阻断）：G-8~G-13（含 L1 追请不可判定·低 / eureka .anchors/ 未核验 / 7 案弱红证 / 多轮时间推进缺 / 编号先占未直构 / F20F19 文档逐行对齐 / trigger 案 N=1 覆盖）；T1 G-0 actual id 缺失；技能创造器包 3 项工具链缺陷；R1 EDGE-D 机械加载率持平", "evidence": ".trae/documents/archive/anchors/branches/f22-cross-branch-coordination/note.md:17"}
- {"item": "残余 = FA-3.6 人类终裁待决（不阻断闭合）", "evidence": ".trae/documents/archive/anchors/branches/f22-cross-branch-coordination/spec.md:18"}

**H-14b 分类登记的条件 / 残余**

- 冷蔵桩：权威取 archive
- 闭合时挂起 G-8~G-13 登记不阻断

**H-14a 登记的闭合证据**

- 闭合面：skill 包谱系 + 打包可复现 + 四闸门警示放行 + 三处终态登记 — `.trae/documents/archive/anchors/branches/f22-cross-branch-coordination/spec.md:17`；SKILL.md 282 行 / SHA256 23EBC03D…30B2；打包 F996DAED…B6BCD；G-0/G-2/G-3/G-4 警示放行
- G-4 交付前审查 = 警示放行（CAUTION-PASS，无 [SOFT_BLOCK]），K1~K8 对账 — `.trae/documents/archive/anchors/branches/f22-cross-branch-coordination/note.md:111`；task_id ses_eea577537ffeTyiWwzvre7K4JS；zip 7 件逐字节 SAME
- 最终交付 = skill 包 v1.1（7 文件）+ 可复现打包件 + 证据全集 — `.trae/documents/archive/anchors/branches/f22-cross-branch-coordination/note.md:147`；SHA256 F996DAED…B6BCD

## 五、关系

- `part_of`：`craft` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/documents/archive/anchors/branches/f22-cross-branch-coordination/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f22-cross-branch-coordination.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261007_模块0_F22跨支线协同纪律skill立项.md`
- `.trae/documents/20261007_模块0_F22跨支线协同纪律skill实现与验证.md`
- `.trae/documents/20261008_模块0_F22闭合与协同技能HISTORY登记.md`

## 六、声明块（全文唯一，置于文档顶部）

