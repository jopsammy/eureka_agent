# FROZEN · f40-test-entry-adapter

> 冻结日期：2026-12-10（人类指令：除黄金基线/宣发外全部支线闭合；激进档）。
> 来源：`.trae/specs/f40-test-entry-adapter`
> 折叠语义：降维三分流（闭合态→台账行 / 残余→登记行 / 全文→冻结+指针桩）。
> 闭合口径：program-level 闭合；残余视作人类裁决通过（accepted），进入活测座签。
> 结果摘要：| 超时被写成 `None` / `False` / 空数组，与「确认不存在」同形 | 三值语义塌陷，红绿误判 | 结果固定六值 + `wall_actual` / `wall_violation` / `exit_code` / `evidence`；超时绝不写空 |
> 残余指针：note.md（冻结区同名文件）
> 归档件数（md）：7
> 桩化：5 个顶层锚点文件
> 复开：新立小 task，不续旧锚。
> 回滚：以本目录冻结副本逐件还原（sha256 见 `_SHA256_manifest.json`）。
