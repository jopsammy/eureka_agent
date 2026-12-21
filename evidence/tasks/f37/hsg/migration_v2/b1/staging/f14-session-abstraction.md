# 任务锚点：f14-session-abstraction
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f14-session-abstraction",
      "subject": {
        "kind": "task",
        "id": "f14-session-abstraction"
      },
      "claim_type": "closure",
      "asserted_status": "F14 主体 + F14d 全支线 = 人类批准闭合（2026-10-04）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g2"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:137726f695f2b772bde3fb4609bc619557c380bfbbd47c863146f8028347ca65",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f14-session-abstraction/tasks.md",
          "hash": "sha256:b62a9cf3649b17481bc3e63a2687a4167978a03c646bbf3230460764c98b0bb7"
        },
        {
          "kind": "file",
          "ref": ".trae/specs/f14-session-abstraction/checklist.md",
          "hash": "sha256:1d460df09872c43f25c08a8a4880f0695538a7d535c95893fcd8503d9666a4c9"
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
        "dependency": "sha256:b62a9cf3649b17481bc3e63a2687a4167978a03c646bbf3230460764c98b0bb7"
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

- **task 标题**：# f14 —— 子会话基础设施奠基 + 会话呈现统一（**F14a/b/c 三分**）—— spec
- **来源目录**：`.trae/specs/f14-session-abstraction`（只读）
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
| `spec.md` | 是 | `.trae/specs/f14-session-abstraction/spec.md` |
| `topology.md` | 否 | `.trae/specs/f14-session-abstraction/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f14-session-abstraction/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f14-session-abstraction/checklist.md` |
| `note.md` | 否 | `.trae/specs/f14-session-abstraction/note.md` |
| `ledger/` | 否 | `.trae/specs/f14-session-abstraction/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md
- 缺失：topology.md、note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f14-session-abstraction/tasks.md`（kind=`file`）— `sha256:b62a9cf3649b17481bc3e63a2687a4167978a03c646bbf3230460764c98b0bb7`
- `.trae/specs/f14-session-abstraction/checklist.md`（kind=`file`）— `sha256:1d460df09872c43f25c08a8a4880f0695538a7d535c95893fcd8503d9666a4c9`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f14-session-abstraction/tasks.md:230`）：

  > F14 主体 + F14d 全支线 = 人类批准闭合（2026-10-04）

- **权威原文**（`.trae/specs/f14-session-abstraction/checklist.md:187`）：

  > E51 整体 = 已闭合（E51-b 挂起）；SB8 总收口 = 已闭合；F14d 全支线 = 人类批准闭合（2026-10-04）

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "E51-b = OB-36/OB-51 当前不可判定（挂起，不影响闭合）", "evidence": ".trae/specs/f14-session-abstraction/spec.md:5"}
- {"item": "I9-#4 真实打包 = 当前不可判定（维持）", "evidence": ".trae/specs/f14-session-abstraction/spec.md:5"}

**H-14a 登记的闭合证据**

- U-4b 全批闭合（乙+ 四批，GN-004 F14a_77/F14a_78） — `.trae/specs/f14-session-abstraction/spec.md:5`；GN-004 F14a_77 / F14a_78
- E51-c 会话级 = 已闭合（C23 五轮复验绿证，GN-004 F14a_75 警示放行） — `.trae/specs/f14-session-abstraction/checklist.md:5`；C23 五轮 / F14a_75
- SB8 总收口 = 本次收口终案回填动作 + 人类批准闭合（2026-10-04） — `.trae/specs/f14-session-abstraction/checklist.md:5`；2026-10-04

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f14-session-abstraction/tasks.md`；`.trae/specs/f14-session-abstraction/checklist.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f14-session-abstraction.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/f14-session-abstraction/note/00_支线总纲与进度.md`
- `.trae/documents/f14-session-abstraction/ledger/20_缺陷与修复台账.md`
- `.trae/documents/20261005_模块0_E4E5产品内入口取代f14不做GUI开关口径.md`
- `.trae/documents/20261005_模块0_E1委派误显与E51c回归.md`

## 六、声明块（全文唯一，置于文档顶部）

