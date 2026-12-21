# 任务锚点：f34-subagent-hang-guard
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f34-subagent-hang-guard",
      "subject": {
        "kind": "task",
        "id": "f34-subagent-hang-guard"
      },
      "claim_type": "evidence",
      "asserted_status": "CP-f34-final | W1-β 联合收口 | 未闭合",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g4"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:ab591e82fe0c32dcfd6cad7018f7eb70aca7f476596862ff90977b26171aa418",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f34-subagent-hang-guard/checklist.md",
          "hash": "sha256:5a3112048b6f7eab17f113b5d1d625e9837d7c63a4306405d8559238eb007b2b"
        },
        {
          "kind": "file",
          "ref": ".trae/specs/f34-subagent-hang-guard/note.md",
          "hash": "sha256:cdd6ec6808f4c33d6e8e88c6a3f4c7d9104ee16056a4b05967ce4a4e820e8373"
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
        "dependency": "sha256:5a3112048b6f7eab17f113b5d1d625e9837d7c63a4306405d8559238eb007b2b"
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

- **task 标题**：# f34 · Subagent 无响应仲裁（Madoka 卡死守卫）· 定形面（spec.md）
- **来源目录**：`.trae/specs/f34-subagent-hang-guard`（只读）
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
| `spec.md` | 是 | `.trae/specs/f34-subagent-hang-guard/spec.md` |
| `topology.md` | 是 | `.trae/specs/f34-subagent-hang-guard/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f34-subagent-hang-guard/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f34-subagent-hang-guard/checklist.md` |
| `note.md` | 是 | `.trae/specs/f34-subagent-hang-guard/note.md` |
| `ledger/` | 是 | `.trae/specs/f34-subagent-hang-guard/ledger/` |

- 已存在：spec.md、topology.md、tasks.md、checklist.md、note.md、ledger/
- 缺失：无

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f34-subagent-hang-guard/checklist.md`（kind=`file`）— `sha256:6bc8f0caf5003d7af4860f58908f50161a68f0a164165c9f7e3ef7726299c962`
- `.trae/specs/f34-subagent-hang-guard/note.md`（kind=`file`）— `sha256:d59685ebf31faf7fae32ee7a0610f05cc6f65b440a9c26239e33fca1c4ff752b`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f34-subagent-hang-guard/checklist.md:37`）：

  > CP-f34-final | W1-β 联合收口 | 未闭合

- **权威原文**（`.trae/specs/f34-subagent-hang-guard/note.md:24`）：

  > C-f34-1 = 人类 2026-10-20 批准（「批准，进入实现」）

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "CP-f34-2 双通道全绿 未闭合（T2/T3 父 fallback 违规待 R2-4）", "evidence": ".trae/specs/f34-subagent-hang-guard/checklist.md:35"}
- {"item": "CP-f34-final W1-β 联合收口 未闭合", "evidence": ".trae/specs/f34-subagent-hang-guard/checklist.md:37"}
- {"item": "未闭合：D-U1 真机 / D-U3 abort 收割 / D-U4 root 自动起搏 / D-U10 通道 B", "evidence": ".trae/specs/f34-subagent-hang-guard/note.md:310"}

**H-14b 分类登记的条件 / 残余**

- CP-f34-final 未闭合

**H-14a 登记的闭合证据**

- CP-f34-0 B0 设计十三审警示放行 + 人类批准 = 已闭合 — `.trae/specs/f34-subagent-hang-guard/checklist.md:33`；2026-10-20 人类批准
- CP-f34-1 改核 + 契约落地 = 已闭合 — `.trae/specs/f34-subagent-hang-guard/checklist.md:34`；核重建 0.0.0-dev-202610211805
- CP-f34-3 接口冻结（M2）+ f27 B6 = 已闭合 — `.trae/specs/f34-subagent-hang-guard/checklist.md:36`；B6 真机

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f34-subagent-hang-guard/checklist.md`；`.trae/specs/f34-subagent-hang-guard/note.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f34-subagent-hang-guard.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261019_模块0_W1β_F34F27整体规划.md`
- `.trae/documents/20261019_模块0_F34F27_集群树仲裁联动协同.md`
- `.trae/documents/20261021_模块0_F34E主进程动作桥.md`
- `.trae/documents/20261022_模块0_f27B6与F34真机动作链.md`
- `.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md`

## 六、声明块（全文唯一，置于文档顶部）

