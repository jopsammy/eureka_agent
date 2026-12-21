# 任务锚点：unfreeze-tune-anchor-purification
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.unfreeze-tune-anchor-purification",
      "subject": {
        "kind": "task",
        "id": "unfreeze-tune-anchor-purification"
      },
      "claim_type": "evidence",
      "asserted_status": "spec 状态：已执行（2026-09-13）——T1~T7 / T9 / T10 已闭合；T8 部分完成（F2 未达成）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g1"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:d805a445ff1c7909e502f18411924e7888e7c9efc91565e1ddc52fb1d4d38b92",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/unfreeze-tune-anchor-purification/spec.md",
          "hash": "sha256:6b9e7feb6352804992cb591c51b564f46290de271130d2a62b3293f3f234b74f"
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
        "dependency": "sha256:6b9e7feb6352804992cb591c51b564f46290de271130d2a62b3293f3f234b74f"
      },
      "provenance": "declared",
      "relations": []
    }
  ]
}
```

> **工艺锚点 / 方法与实践案例** · `claim_type=evidence` · scope=`f37/homura-s-gun` · `status=declared`
>
> 本文件由 **H-14c** 从真实 `.trae` task 四锚与证据**映射**生成（staging，位于 `test_reports/f37/hsg/h14/documents/`）。机器可读声明只存在于顶部唯一的 `anchor-header` 块中；正文仅供人类阅读，不参与声明语义。

- **task 标题**：锚点净化技能——分层解冻与一锅端调优：施工 spec
- **来源目录**：`.trae/specs/unfreeze-tune-anchor-purification`（只读）
- **映射来源**：`test_reports/f37/hsg/h14/a/inventory.json`、`test_reports/f37/hsg/h14/b/classification.json`
- **生成器**：`h14c-gen/v1`

## 一、本文件是什么（性质与边界）

- 这是**真实 task 锚点**的文档化映射，不是 legacy 86 归档，也不是合成样张。
- `asserted_status` 抄录 H-14a 的 `status_raw.value` 原文；`authority` 只认原四锚文档中显式的人类批准或 GN-004 结论。
- 本文件**不重新裁定** task 闭合，不把「任务已闭合」自动升格为人类权威，不把 GN-004 单侧结论写成 `human`。
- `status=declared` 是 claim **生命周期**（由 H-14a `status_bucket_derived=partial` 映射：closed/terminal-dispatch→closed，open/partial→declared，not-started→unverified），**语义状态**见 §三原文引用。

## 二、四锚与证据索引

| 锚 | 存在 | 路径 |
|---|---|---|
| `spec.md` | 是 | `.trae/specs/unfreeze-tune-anchor-purification/spec.md` |
| `topology.md` | 否 | `.trae/specs/unfreeze-tune-anchor-purification/topology.md` |
| `tasks.md` | 是 | `.trae/specs/unfreeze-tune-anchor-purification/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/unfreeze-tune-anchor-purification/checklist.md` |
| `note.md` | 否 | `.trae/specs/unfreeze-tune-anchor-purification/note.md` |
| `ledger/` | 否 | `.trae/specs/unfreeze-tune-anchor-purification/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md
- 缺失：topology.md、note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/unfreeze-tune-anchor-purification/spec.md`（kind=`file`）— `sha256:6b9e7feb6352804992cb591c51b564f46290de271130d2a62b3293f3f234b74f`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/unfreeze-tune-anchor-purification/spec.md:15`）：

  > spec 状态：已执行（2026-09-13）——T1~T7 / T9 / T10 已闭合；T8 部分完成（F2 未达成）

- **权威原文**（`.trae/specs/unfreeze-tune-anchor-purification/spec.md:15`）：

  > T11 交付前审查 = GN-004 警示放行（无 BLOCK/SOFT_BLOCK）

- **权威归类**：H-14a `authority_raw=gn004` → 本 claim `authority.kind=gn004`、`authority.actor=gn004`；支持度标签 `asserted`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "F2 窗口化多样本采样未达成（60/60 次为推演，实证=0；需多真实独立 LLM 窗口回放）", "evidence": ".trae/specs/unfreeze-tune-anchor-purification/checklist.md:42"}
- {"item": "H2 A 样本 current-note-v4.md 内部矛盾「当前不可判定」，待人类裁决", "evidence": ".trae/specs/unfreeze-tune-anchor-purification/checklist.md:56"}
- {"item": "O3 人类裁决闸门 2 次未获取（已按 [V] 发起 AskUserQuestion），登记为悬空请示，本项未闭合", "evidence": ".trae/specs/unfreeze-tune-anchor-purification/checklist.md:108"}

**H-14b 分类登记的条件 / 残余**

- T8 部分完成；F2 未达成（当前不可判定）

**H-14a 登记的闭合证据**

- 25 项台账逐项三态取值无空值 — `.trae/specs/unfreeze-tune-anchor-purification/checklist.md:19`；25 项，取值 {已闭合, 当前不可判定, 移交+受让人}
- T11 GN-004 交付前审查警示放行 — `.trae/specs/unfreeze-tune-anchor-purification/checklist.md:107`；无 BLOCK/SOFT_BLOCK；O-2 观察项就地处理

## 五、关系

- `part_of`：`craft` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/unfreeze-tune-anchor-purification/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/unfreeze-tune-anchor-purification.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20260912_模块0_锚点净化技能升级.md`
- `.trae/documents/20260912_模块0_锚点净化技能进度note.md`
- `.trae/documents/20260912_模块0_锚点净化结构增强.md`
- `.trae/documents/20260913_模块0_锚点净化产物落点纪律.md`

## 六、声明块（全文唯一，置于文档顶部）

