# 任务锚点：f37-homura-s-gun
```anchor-header
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "h14.task.f37-homura-s-gun",
      "subject": {
        "kind": "task",
        "id": "f37-homura-s-gun"
      },
      "claim_type": "evidence",
      "asserted_status": "W1/W2/W3/W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行）；W6/H-13 P0 产品 dev 验证通过",
      "asserted_by": {
        "kind": "subagent",
        "actor": "h14c-g4"
      },
      "asserted_at": "2026-11-01T19:20:00+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:7737e6733d489551623f53a238f8ec2eaecc713abd9cdec3a78d66c0aeec6fc3",
      "evidence": [
        {
          "kind": "file",
          "ref": ".trae/specs/f37-homura-s-gun/spec.md",
          "hash": "sha256:ff5d414ca70bff66652422a47701bae81426f4c8af40a9f71393b65f4a483ac7"
        },
        {
          "kind": "file",
          "ref": ".trae/specs/f37-homura-s-gun/tasks.md",
          "hash": "sha256:727efce67e2d3f7f24d1cb63094775830376a0c0652fffeff16a8858813157a2"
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
        "dependency": "sha256:ff5d414ca70bff66652422a47701bae81426f4c8af40a9f71393b65f4a483ac7"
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

- **task 标题**：# f37 · Homura-s-gun System · 锚点契约与信号系统（spec.md）
- **来源目录**：`.trae/specs/f37-homura-s-gun`（只读）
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
| `spec.md` | 是 | `.trae/specs/f37-homura-s-gun/spec.md` |
| `topology.md` | 是 | `.trae/specs/f37-homura-s-gun/topology.md` |
| `tasks.md` | 是 | `.trae/specs/f37-homura-s-gun/tasks.md` |
| `checklist.md` | 是 | `.trae/specs/f37-homura-s-gun/checklist.md` |
| `note.md` | 否 | `.trae/specs/f37-homura-s-gun/note.md` |
| `ledger/` | 否 | `.trae/specs/f37-homura-s-gun/ledger/` |

- 已存在：spec.md、topology.md、tasks.md、checklist.md
- 缺失：note.md、ledger/

**证据（真实字节 sha256，可复算）**

- `.trae/specs/f37-homura-s-gun/spec.md`（kind=`file`）— `sha256:553cf51c65f65a364f2ffc5f7c0a7d4dcb63e8340fe2bb6acffcc91374a4307c`
- `.trae/specs/f37-homura-s-gun/tasks.md`（kind=`file`）— `sha256:8d328c16bd3d607e18404dea9df855f9822eb887925e923d87f72ae112eda2a2`
- `test_reports/f37/hsg/h14/a/inventory.json`（kind=`report`）— `sha256:dbc179d68d3a666c7af72bd6913037fe9f2c5e27717fcc9463ef7f4867efe2e3`
- `test_reports/f37/hsg/h14/b/classification.json`（kind=`report`）— `sha256:b325bf6de8b0d970d64cb870ef52e9a5a0200a7866a81b22e2cabc76a388aba0`

**复算命令**

```text
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

## 三、状态与权威依据（原文引用）

- **状态原文**（`.trae/specs/f37-homura-s-gun/spec.md:3`）：

  > W1/W2/W3/W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行）；W6/H-13 P0 产品 dev 验证通过

- **权威原文**（`.trae/specs/f37-homura-s-gun/tasks.md:75`）：

  > 人类门 H1 已于 2026-10-30 批准。

- **权威归类**：H-14a `authority_raw=human+gn004` → 本 claim `authority.kind=human`、`authority.actor=human+gn004`；支持度标签 `supported`。
  - 口径：`human` / `human+gn004` → 有人类认证（`supported`）；`gn004` 单侧 → 仅独立审查结论（`asserted`，**不得**写成 SUPPORTED）；`none` → 未获认证（`none`，**不得**伪造）。
  - `authority.decided_at` 记录**本次映射声明的时刻**，不是原始裁决时刻；原始裁决原文见上方引用行。
  - 机器绿 / 测试数字 / checklist 打勾**未**计为人类权威（沿用 H-14a 口径）。

## 四、未闭合项 / 残余（原文照录）

- {"item": "C-HSG-1 部分：H2 最终签收未发生", "evidence": ".trae/specs/f37-homura-s-gun/checklist.md:32"}
- {"item": "C-HSG-6 legacy 86 人类复核未发生，未闭合", "evidence": ".trae/specs/f37-homura-s-gun/checklist.md:37"}
- {"item": "C-HSG-10 UI 未闭合（待人类观感/产品 live）", "evidence": ".trae/specs/f37-homura-s-gun/checklist.md:41"}
- {"item": "C-HSG-12 未闭合（T3/人类签收/真实迁移窗口未执行）", "evidence": ".trae/specs/f37-homura-s-gun/checklist.md:43"}
- {"item": "C-HSG-16 live 未执行/待人类活测", "evidence": ".trae/specs/f37-homura-s-gun/checklist.md:47"}
- {"item": "C-HSG-21 H-14 未启动", "evidence": ".trae/specs/f37-homura-s-gun/checklist.md:52"}
- {"item": "C-HSG 最终闭合仍待人类签收", "evidence": ".trae/specs/f37-homura-s-gun/checklist.md:20"}
- {"item": "未执行/待人类：C-HSG-16 live、C-HSG-10 产品面观感、C-HSG-12 真实迁移/封存、CH-HSG-1/2、H2 最终签收", "evidence": ".trae/specs/f37-homura-s-gun/tasks.md:536"}
- {"item": "F37 未最终闭合（spec 状态行原文）", "evidence": ".trae/specs/f37-homura-s-gun/spec.md:3"}

**H-14b 分类登记的条件 / 残余**

- W1-W4 闭合 / W5 T3 警示放行 / W6 未闭合；H2 最终签收未发生

**H-14a 登记的闭合证据**

- W1 闭合（CAUTION-PASS；P0=0、P1=0） — `.trae/specs/f37-homura-s-gun/tasks.md:54`；G-HSG-W1 ses_e75cc75d8ffeSn6oazaLmQ1y1p
- W2 闭合（CAUTION-PASS；P0=0、P1=0） — `.trae/specs/f37-homura-s-gun/tasks.md:55`；G-HSG-W2 ses_e7530160dffev3yebArrVRqZDH
- W3 H-03 闭合（CAUTION-PASS；P0=0、P1=0） — `.trae/specs/f37-homura-s-gun/tasks.md:56`；G-HSG-1 ses_e74b38780ffe7vIZzPWxgRaYbo
- W4 闭合（CAUTION-PASS；r4 P0=0、P1=0） — `.trae/specs/f37-homura-s-gun/tasks.md:58`；G-HSG-W4 ses_e742919aaffevgDuAyKXPAdVYK
- W5 机器闭环（CAUTION-PASS；r2 P0=0、P1=0） — `.trae/specs/f37-homura-s-gun/tasks.md:63`；G-HSG-W5 ses_e737801bbffeZZOFa2S9StcNf9
- G-HSG-2 T3 接受（警示放行；r3 P0=0、P1=0、P2=7） — `.trae/specs/f37-homura-s-gun/tasks.md:64`；ses_e734bc5eeffe0V0OkBTnhh4Dk1
- W6 P0 产品 dev 验证通过（archive 86 可见） — `.trae/specs/f37-homura-s-gun/tasks.md:560`；archive 86；86 gems/1 cluster/87 nodes
- C-HSG-20 风格已批准冻结；86 文档 H-01/H-02 86/86 — `.trae/specs/f37-homura-s-gun/checklist.md:51`；v2 样张 140/140

## 五、关系

- `part_of`：`state` 族 · task anchor 集合 `f37/homura-s-gun`
- `evidenced_by`：`.trae/specs/f37-homura-s-gun/spec.md`；`.trae/specs/f37-homura-s-gun/tasks.md`；`test_reports/f37/hsg/h14/a/inventory.json`；`test_reports/f37/hsg/h14/b/classification.json`
- `document_ref`：`test_reports/f37/hsg/h14/documents/f37-homura-s-gun.md`
- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）
- `legacy_bucket`：不适用（本文件映射真实 `.trae` task，非 legacy 86 归档）
- `relation_note`：`f37-b7-reconcile-overhaul` 与 `f37-homura-s-gun` 为 predecessor / 活跃 关系；本文件**并列抄录**，不裁定生效关系。

**documents 引用（H-14a `documents_refs`，非 claim，不作证据哈希）**

- `.trae/documents/f37-homura-s-gun/leaf-L1.md`
- `.trae/documents/f37-homura-s-gun/leaf-L2.md`
- `.trae/documents/f37-homura-s-gun/leaf-L3.md`
- `.trae/documents/f37-homura-s-gun/leaf-L4.md`
- `.trae/documents/20261030_模块0_Homura-s-gun_系统诊断与架构.md`
- `.trae/documents/20261030_模块2_Homura规则与治理族工具恢复.md`
- `.trae/documents/20261029_模块0_F37事件活性与健康判定修复.md`
- `.trae/documents/20261030_模块0_F37卡滞根因诊断.md`

## 六、声明块（全文唯一，置于文档顶部）

