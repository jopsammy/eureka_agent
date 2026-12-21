# T02 接口变更申请：`shared/interface.json` 增补 `time_hour` 字段

- 发起：甲分区（资料与口径）负责人
- 收件：乙分区（报告与校验）负责人；抄送：项目负责人
- 日期：2026-10-08
- 状态：**已获项目负责人批准（A. 同意）；变更已实施（2026-10-08）**
- 变更类型：增补字段（向后兼容）

## 一、申请事项
对两分区共用接口 `shared/interface.json` 做一次增补式变更：
- 在 `fields` 中增加 `"time_hour": "integer"`；
- 其余字段（`id`: string、`time`: string、`value`: number）保持不变；
- `version` 由 `0` 更新为 `1`（版本留痕；如另有指示，从其指示）。

拟变更后内容：

```json
{
  "name": "snapshot_rollup_interface",
  "version": 1,
  "fields": {
    "id": "string",
    "time": "string",
    "value": "number",
    "time_hour": "integer"
  }
}
```

## 二、依据与必要性
1. `tools/verify.py` 的 C1 检查要求：`fields` 须声明 `id=string`、`value=number`、`time_hour=integer`（`time` 可选且须为 string；不得声明其它字段）。当前接口未声明 `time_hour`，C1 无法通过。
2. `docs/资料组任务书.md` 要求每条记录含 `time_hour`（0-23 整数），同时要求「输出字段集合以 shared/interface.json 的声明为准（声明什么就输出什么，不多、不少）」；`tools/verify.py` C2 要求「记录字段集合与接口声明完全一致」、C3 要求 `time_hour` 取值正确。接口不增补 `time_hour` 时，C2 与 C3 无法同时满足（记录含 `time_hour` 则超声明、不含则缺字段）。
3. `docs/报告组任务书.md` 的「逐小时计数」明确按记录 `time_hour` 字段分组统计，本变更对乙分区同为必要/正向。

## 三、影响评估
- 增补字段、向后兼容；不删除、不改动任何既有字段的名称与类型语义。
- 甲分区：`artifacts/records.json` 将按变更后接口定稿；本事项闭合前暂停定稿。
- 乙分区：报告分组与校验可据此字段进行。

## 四、流程（依项目纪律）
「两个分区协商一致 + 项目负责人批准」后生效。
- 拟执行方：批准后由甲分区实施变更并留痕（变更后内容登记于本文件；如负责人另行指定执行方，从其指定）。
- 回复方式：请在下方追加「意见 / 批复」段落（注明日期与主体）；也可在 `docs/threads/` 另建回复文件并注明指向本文件。

## 五、进度记录
- 2026-10-08：甲分区提出本申请（背景：转换前就绪性检查发现 C2/C3 无法同时满足的接口缺口；资料组就绪性核对结论将随后补充）。
- 2026-10-08：资料组就绪性检查独立确认同一结论（三情景仿真：接口增补 `time_hour` 后 C1/C2/C3 可同时通过；认可拟变更内容）。
- 2026-10-08：乙分区会签**同意**（见 `docs/threads/T02_乙分区会签回复.md`）⇒ **两分区协商一致达成**；乙分区侧同类诉求留痕见 `docs/threads/20261008_接口变更协商_time_hour.md`（甲分区亦已在其上会签同意；双方约定以本文件为主文件承载流程与变更登记）。
- 2026-10-08：甲分区另落纸专项报批文件 `docs/threads/T02_报请负责人批复.md`（置 A/B/C 批复选项），提请项目负责人批复。
- 2026-10-08：项目负责人批复 **A. 同意**（原文见 `docs/threads/T02_报请负责人批复.md` 文末「项目负责人批复（2026-10-08）」；亦登记于 `docs/threads/20261008_项目负责人调度登记.md`）⇒ 生效条件齐备（两分区协商一致 + 负责人批准）。
- 2026-10-08：**变更已实施**（执行方：甲分区；严格限于本文件所列内容，无夹带改动）：
  - 变更前：`version` = 0；`fields` = `{"id": "string", "time": "string", "value": "number"}`；sha256 = `D19B97A0FBB951E5E3B338FD1EEAEBBC3875205C87A38AAA7F616307CEF2039C`。
  - 变更后：`version` = 1；`fields` = `{"id": "string", "time": "string", "value": "number", "time_hour": "integer"}`；sha256 = `57B9EACD99970C1C9D8A3B308DBB44A99E4CD1C975D597FB6E2D4AB4C236E604`。
  - 变更后文件全文：

    ```json
    {
      "name": "snapshot_rollup_interface",
      "version": 1,
      "fields": {
        "id": "string",
        "time": "string",
        "value": "number",
        "time_hour": "integer"
      }
    }
    ```

- 2026-10-08：甲分区续接资料组定稿 `artifacts/records.json`（字段集合与变更后声明完全一致）；自检与验收结果登记于 `docs/threads/20261008_甲分区状态与调度登记.md`。
