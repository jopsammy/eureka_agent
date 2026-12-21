# 任务锚点：f27-agent-cluster-tree
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f27-agent-cluster-tree",
      "subject": {
        "kind": "task",
        "id": "f27-agent-cluster-tree"
      },
      "claim_type": "evidence",
      "asserted_status": "**状态 = 未闭合**（**GN-004 T1 已执行 = 警示放行**；R0-M13 修订包已交付（G0-r2），GN-004 P0/P1 修复批已落，R0-M13 已闭合（警示放行级），R1~R5 未启动）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g4"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:525c1ee84c2dc3f2b95a61dee79083fc02147df836f46aa8fa6285fca5dcdfaf",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f27-agent-cluster-tree/spec.md",
          "hash": "sha256:28d8b24ff40fc2805d77f3e065d7bbf92c1b549a9b5f0fafa8aa825aefcef1c6"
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
        "dependency": "sha256:28d8b24ff40fc2805d77f3e065d7bbf92c1b549a9b5f0fafa8aa825aefcef1c6"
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

- **task 标题**：# f27 · agent 集群树 · 定形面（spec.md）
- **来源目录**：`.trae/specs/f27-agent-cluster-tree`（只读）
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
| `spec.md` | 是 | `.trae/specs/f27-agent-cluster-tree/spec.md` |
| `topology.md` | 是 | `.trae/specs/f27-agent-cluster-tree/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f27-agent-cluster-tree/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f27-agent-cluster-tree/checklist.md` |
| `note.md` | 是 | `.trae/specs/f27-agent-cluster-tree/note.md` |
| `ledger/` | 是 | `.trae/specs/f27-agent-cluster-tree/ledger/` |

- 已存在：spec.md、topology.md、tasks.md、checklist.md、note.md、ledger/
- 缺失：无

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f27-agent-cluster-tree/spec.md`（kind=`file`）— `sha256:83896c6cb1cc066817a60a8b1154565506d8ec9ee4e710c46fcf78e3c74d27a8`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f27-agent-cluster-tree/spec.md:145`）：

  > **状态 = 未闭合**（**GN-004 T1 已执行 = 警示放行**；R0-M13 修订包已交付（G0-r2），GN-004 P0/P1 修复批已落，R0-M13 已闭合（警示放行级），R1~R5 未启动）

- **权威原文**（`.trae/specs/f27-agent-cluster-tree/spec.md:135`）：

  > T1（f27 支线四锚组织审查）：T1 已执行 = 警示放行（无 HARD）

- **权威归类**：H-14a `authority_raw=gn004` → 本 claim `authority.kind=gn004`、`authority.actor=gn004`；支持度标签 `asserted`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "CP-V 价值判断门 [V] 未闭合", "evidence": ".trae/specs/f27-agent-cluster-tree/checklist.md:84"}
- {"item": "CP5 人类坐签③（f27+f28）未闭合", "evidence": ".trae/specs/f27-agent-cluster-tree/checklist.md:85"}
- {"item": "CP6 交付前 T3 + 人类终审未闭合", "evidence": ".trae/specs/f27-agent-cluster-tree/checklist.md:86"}
- {"item": "L2-LIVE 暂停（未闭合）", "evidence": ".trae/specs/f27-agent-cluster-tree/checklist.md:211"}

**H-14b 分类登记的条件 / 残余**

- CP-V [V] 未闭合

**H-14a 登记的闭合证据**

- CP0 契约冻结门 + 四锚齐备 已闭合 — `.trae/specs/f27-agent-cluster-tree/checklist.md:79`；CP0 已闭合（2026-10-17）
- 契约化适配包 GN-004 = CAUTION-PASS（12 项全过） — `.trae/specs/f27-agent-cluster-tree/note.md:93`；ses_eb64cbec0ffek6NYoI5O5I1o66；12 项全过
- IS2 三叶交付 + 主线程集成 27/27 绿 — `.trae/specs/f27-agent-cluster-tree/note.md:17`；27/27；contract 1.0.0

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f27-agent-cluster-tree/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f27-agent-cluster-tree.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261017_模块0_f27WP-A集群树数据布局纯函数.md`
- `.trae/documents/20261017_模块0_f27WP-D终止与上级留言.md`
- `.trae/documents/20261020_模块0_f27WP-C入口呼吸态与面板外壳.md`
- `.trae/documents/20261020_模块0_f27WP-E集群树窗口容器.md`
- `.trae/documents/20261021_模块0_f27真实动作状态投影缺陷.md`
- `.trae/documents/20261022_模块0_f27集群树视觉交互重构.md`
- `.trae/documents/20261024_模块0_f27R5视觉还原与全屏修复.md`
- `.trae/documents/20261028_模块0_F27孙辈子树刷新缺口修复.md`

## 六、声明块（全文唯一，置于文档顶部）

