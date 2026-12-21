# FROZEN · f38-undo-turn-projection

> 冻结日期：2026-12-10（人类指令：除黄金基线/宣发外全部支线闭合；激进档）。
> 来源：`.trae/specs/f38-undo-turn-projection`
> 折叠语义：降维三分流（闭合态→台账行 / 残余→登记行 / 全文→冻结+指针桩）。
> 闭合口径：program-level 闭合；残余视作人类裁决通过（accepted），进入活测座签。
> 结果摘要：4. P0-R1 已闭合：确认 CUI reverse delta 为真实源、CUI 无 turn 语义、`covered` 缺失会导致 `no_safe_checkpoint`、空窗口会产生空计划 applied、`leg` 必须 artifact、reason 枚举冻结。
> 残余指针：note.md（冻结区同名文件）
> 归档件数（md）：5
> 桩化：5 个顶层锚点文件
> 复开：新立小 task，不续旧锚。
> 回滚：以本目录冻结副本逐件还原（sha256 见 `_SHA256_manifest.json`）。
