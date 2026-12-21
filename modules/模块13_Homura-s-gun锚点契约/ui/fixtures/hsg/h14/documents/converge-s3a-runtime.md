# 任务锚点：converge-s3a-runtime
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.converge-s3a-runtime",
      "subject": {
        "kind": "task",
        "id": "converge-s3a-runtime"
      },
      "claim_type": "closure",
      "asserted_status": "S3a-runtime 已正式闭合（2026-08-21）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g1"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:81a23a1e96c60bb459247fcd885497decbe82e984484c5bb016375fe8446737b",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/converge-s3a-runtime/spec.md",
          "hash": "sha256:983588dd30e8d1719a00fe6162ed5237a4f9e18d3da9ea5e26c7ef6eccf9c96b"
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
        "dependency": "sha256:983588dd30e8d1719a00fe6162ed5237a4f9e18d3da9ea5e26c7ef6eccf9c96b"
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

- **task 标题**：S3a 真实运行时收敛规格（路线 C）
- **来源目录**：`.trae/specs/converge-s3a-runtime`（只读）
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
| `spec.md` | 是 | `.trae/specs/converge-s3a-runtime/spec.md` |
| `topology.md` | 否 | `.trae/specs/converge-s3a-runtime/topology.md` |
| `tasks.md` | 是 | `.trae/specs/converge-s3a-runtime/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/converge-s3a-runtime/checklist.md` |
| `note.md` | 否 | `.trae/specs/converge-s3a-runtime/note.md` |
| `ledger/` | 否 | `.trae/specs/converge-s3a-runtime/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md
- 缺失：topology.md、note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/converge-s3a-runtime/spec.md`（kind=`file`）— `sha256:983588dd30e8d1719a00fe6162ed5237a4f9e18d3da9ea5e26c7ef6eccf9c96b`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/converge-s3a-runtime/spec.md:7`）：

  > S3a-runtime 已正式闭合（2026-08-21）

- **权威原文**（`.trae/specs/converge-s3a-runtime/spec.md:7`）：

  > Case 1-8 全部通过（Case 5 条件通过）+ GN-004 T3 交付前审查 CAUTION-PASS + 人类批准闭合（2026-08-21「批准」）

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "Case 5 条件通过（apply_patch 变体未暴露于当前 GPT 模型，bash 路径实测 deny）", "evidence": ".trae/specs/converge-s3a-runtime/checklist.md:5"}
- {"item": "S3b 暂缓启动，保持「未开始」（人类指令 2026-08-21「不要进入S3b」）", "evidence": ".trae/specs/converge-s3a-runtime/checklist.md:5"}

**H-14a 登记的闭合证据**

- 四项闭合条件同时满足 — `.trae/specs/converge-s3a-runtime/checklist.md:5`；Case 1-8 全过；Case 5 条件通过；8 观察项已处理/登记；人类「批准」
- 66 个未勾选框属历史勾选滞后，非未完成 — `.trae/specs/converge-s3a-runtime/checklist.md:7`；purify_scan.py 报「自称未闭合 66」为机械读数

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/converge-s3a-runtime/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/converge-s3a-runtime.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20260816_模块3_S3a真实运行时收敛结论.md`
- `.trae/documents/20260816_模块3_S3a_submission事务收敛策略.md`
- `.trae/documents/20260821_模块3_S3a闭合与锚点对齐.md`
- `.trae/documents/20260821_模块3_S3aCase8通过_锚点对齐.md`

## 六、声明块（全文唯一，置于文档顶部）

