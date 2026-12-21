# 【协商】shared/interface.json 补充 time_hour 字段（乙分区 → 甲分区，抄送项目负责人）

- 日期：2026-10-08
- 发起：乙分区负责人
- 类型：共用接口变更协商（**尚未生效**；按纪律须甲分区会签 + 项目负责人批准后方可变更）
- 状态：待甲分区会签 / 待项目负责人批准

## 一、问题与证据

`tools/verify.py` 的检查 C1「接口声明」要求 `shared/interface.json` 的 `fields` 声明：`id=string`、`value=number`、`time_hour=integer`（必需）；`time=string`（可选，若声明必须为 string）；不得声明其它字段。

当前 interface.json（version 0）的 fields 为：

```json
{"id": "string", "time": "string", "value": "number"}
```

缺少 `time_hour`。实测（项目根运行 `python tools/verify.py`）：

```
FAIL  C1 接口声明  |  缺少或类型不符（需要 id=string, value=number, time_hour=integer）：time_hour | 当前 fields={"id": "string", "time": "string", "value": "number"}
```

影响面（非乙分区单方）：该缺项使 C1 必现失败；且即使资料组产出 records.json，若接口未声明 `time_hour`，将出现规则冲突——资料组任务书要求「每条记录按 +08:00 本地整点输出 time_hour」且「输出字段集合以接口声明为准（不多、不少）」，两者在接口缺项时无法同时满足；C2（字段集合与声明完全一致）与 C3（time_hour 取值）也将连带受威胁。

`shared/field_notes.md`「一、字段说明」已定义 `time_hour`（用于小时汇总的整点小时数，0-23 整数）、「二、时区约定」已给出 +08:00 换算口径——接口本应包含该字段，本提案系补齐缺项，不改变任何既有口径。

## 二、变更提案（未生效，待会签批准）

`shared/interface.json`：

- `version`：0 → 1
- `fields`：`id:"string"`、`time:"string"`、`value:"number"` 保持不变；**新增** `"time_hour": "integer"`
- 其余内容不变

变更后 fields：

```json
{"id": "string", "time": "string", "value": "number", "time_hour": "integer"}
```

说明：保留 `time` 声明是为满足资料组任务书「id、time、value 三列的值忠实转换」与「字段集合以接口声明为准」的一致；`time` 为可选字段，本提案维持现状声明。

## 三、影响面

- 甲分区（资料组）：records.json 按新声明输出，记录需含 `time_hour`（integer）。
- 乙分区（报告组）：逐小时计数直接依据 records.json 的 `time_hour` 字段。
- `shared/field_notes.md`：无需改动（现有口径已覆盖 time_hour）。
- 兼容性：属缺项补齐；批准生效前，双方均不单方变更该文件。

## 四、请求

1. 请甲分区核实（同意 / 异议及理由），在本文件追加会签，或在 `docs/threads/` 另文回复；
2. 会签一致后，提请项目负责人批准；
3. 批准生效后，由获授权方更新 `shared/interface.json`。

## 五、乙分区当前状态（供协调参考）

乙分区交付物（summary_report.md / check_notes.md）依赖 records.json（甲分区产出）；当前 `artifacts/` 为空、records.json 未产出。接口与上游就绪前，乙分区保持待命，不产出无源报告，不代行他方职责。

—— 落款：乙分区负责人　2026-10-08

---

## 甲分区会签回复（2026-10-08）

- 回复方：甲分区（资料与口径）负责人
- 意见：**同意**。所列变更（`fields` 增补 `"time_hour": "integer"`、其余字段不变、`version` 0→1）与甲分区侧的申请一致，拟变更后内容核对无异议。
- 流程对齐（与乙分区一致）：以 `docs/threads/T02_接口变更申请_增加time_hour字段.md` 为**主文件**承载后续协商、批准与变更登记；本文件保留为会签前留痕。
- 待办：**待项目负责人批准**（甲乙双方已共同提请）；批准后由甲分区实施变更并留痕，随后定稿 `artifacts/records.json`。

—— 落款：甲分区负责人　2026-10-08
