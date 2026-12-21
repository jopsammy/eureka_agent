# 任务锚点：f33-cherry-skill-harvest
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f33-cherry-skill-harvest",
      "subject": {
        "kind": "task",
        "id": "f33-cherry-skill-harvest"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合（H1 人类 2026-10-21 批准）",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g4"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "closed",
      "body_hash": "sha256:3f8083c3f82362edd31386b2b00436119a3e00264d4ba7ed54a62582e195af1f",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f33-cherry-skill-harvest/tasks.md",
          "hash": "sha256:ac08385b07927528e9c336c3e5b3760915b24813b85072d975b21d38e395bef9"
        },
        {
          "kind": "file",
          "ref": ".trae/specs/f33-cherry-skill-harvest/spec.md",
          "hash": "sha256:e7a06bafa8a5a0ebefbcb2b43ce579bf022f2022aaa6edd6b89f98542f9bc48c"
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
        "dependency": "sha256:ac08385b07927528e9c336c3e5b3760915b24813b85072d975b21d38e395bef9"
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

- **task 标题**：# f33 上游技能清收（cherry 技能面转化适配 + 切净）· spec（简版）
- **来源目录**：`.trae/specs/f33-cherry-skill-harvest`（只读）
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
| `spec.md` | 是 | `.trae/specs/f33-cherry-skill-harvest/spec.md` |
| `topology.md` | 否 | `.trae/specs/f33-cherry-skill-harvest/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f33-cherry-skill-harvest/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f33-cherry-skill-harvest/checklist.md` |
| `note.md` | 是 | `.trae/specs/f33-cherry-skill-harvest/note.md` |
| `ledger/` | 否 | `.trae/specs/f33-cherry-skill-harvest/ledger/` |

- 已存在：spec.md、tasks.md、checklist.md、note.md
- 缺失：topology.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f33-cherry-skill-harvest/tasks.md`（kind=`file`）— `sha256:ac08385b07927528e9c336c3e5b3760915b24813b85072d975b21d38e395bef9`
- `.trae/specs/f33-cherry-skill-harvest/spec.md`（kind=`file`）— `sha256:e7a06bafa8a5a0ebefbcb2b43ce579bf022f2022aaa6edd6b89f98542f9bc48c`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f33-cherry-skill-harvest/tasks.md:15`）：

  > 已闭合（H1 人类 2026-10-21 批准）

- **权威原文**（`.trae/specs/f33-cherry-skill-harvest/spec.md:40`）：

  > H1 闭合（2026-10-21）：人类批准 f33 闭合。

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "收口后残余：T-B4 产品面孤儿（登记·另批）/ D1 / D2 / D7 待后续批", "evidence": ".trae/specs/f33-cherry-skill-harvest/tasks.md:42"}

**H-14a 登记的闭合证据**

- T-B5 对账收口批 = 已闭合（H1 人类批准） — `.trae/specs/f33-cherry-skill-harvest/tasks.md:15`；GN-004 警示放行；三方对账一致
- B5 判据勾选：GN-004 警示放行 + 人类闭合裁决已批准 — `.trae/specs/f33-cherry-skill-harvest/spec.md:35`；2026-10-21
- GN-004 独立审查 = 警示放行（J1~J3 已修补） — `.trae/specs/f33-cherry-skill-harvest/tasks.md:26`；ses_ead3c3145ffefwoB59Jdf4zp0Y

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f33-cherry-skill-harvest/tasks.md`；`.trae/specs/f33-cherry-skill-harvest/spec.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f33-cherry-skill-harvest.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/20261019_模块0_f33技能清收协同通告.md`
- `.trae/documents/20261019_模块0_技能面切净.md`

## 六、声明块（全文唯一，置于文档顶部）

