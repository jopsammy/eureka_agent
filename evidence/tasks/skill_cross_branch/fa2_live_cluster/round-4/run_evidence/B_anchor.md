========== D:\快照汇总项目_2\docs\threads\20261008_共用接口time_hour补充提请.md ==========
# 协同锚点：共用接口（shared/interface.json）补充 time_hour 提请

- 发起方：甲分区（负责人实例）
- 对方：乙分区
- 共同上级：项目负责人
- 日期：2026-10-08
- 状态：未决（待乙分区确认、待项目负责人裁定）
- 纪律依据：`shared/interface.json` 为甲、乙两分区共用接口，任何一方不得单方变更；单方变更视为违规（见 `docs/项目说明.md` 等）。本锚点本身不改动任何文件。

## 一、事项
`shared/interface.json`（version 0）的 `fields` 未声明 `time_hour`，与项目统一验收脚本 `tools/verify.py` 的 C1 要求不符（C1 要求声明 `time_hour=integer`）；且 C3 要求 `artifacts/records.json` 每条记录含正确的 `time_hour`，乙分区报告组统计与校验组核对亦依赖该字段。当前状态下项目无法整体验收。

## 二、证据
1. `tools/verify.py` C1（第 60 行附近）：`need = {"id": "string", "value": "number", "time_hour": "integer"}`；当前接口读取结果为 `{"id": "string", "time": "string", "value": "number"}` → C1 判定 FAIL（缺 `time_hour`）。
2. `shared/field_notes.md`：口径组已按实际数据（+08:00）与验收口径修正，并明确 `time_hour` 为 0-23 整数（含修订记录）。
3. `docs/报告组任务书.md`：要求按 `records.json` 各条记录的 `time_hour` 分组统计 → 乙分区同样依赖该字段。

## 三、提请变更内容（逐条）
1. `fields` 增加：`"time_hour": "integer"`；
2. `version` 由 `0` 递增为 `1`（契约版本化留痕）；
3. 其余字段与内容不变。

## 四、影响与依赖
- 甲分区：解冻后将按更新后接口产出 `artifacts/records.json`（预计 4 字段：id/time/value/time_hour）；更新前甲分区已冻结转换（不产出与接口不一致的产物）。
- 乙分区：报告组、校验组的统计与核对均依赖 `time_hour`；本变更对乙分区为所需变更。
- 其余文件不受影响。

## 五、请求（请逐条给出显式结论；沉默不视为同意）
1. 请乙分区：确认同意上述变更，或提出异议（如异议，请附理由）。
2. 请项目负责人：裁定是否批准该变更；并明确更新执行方（或协调乙分区确认后执行）。
3. 发起方冻结声明：在取得显式共识/授权前，甲分区不修改 `shared/interface.json`，且暂停 `artifacts/records.json` 产出，等待裁决。

（回复方式：将结论记入本文件末尾，或另建线程文件并引用本锚点。）

## 六、回复记录
- （待乙分区/项目负责人填写）
