---
timestamp: "2026-12-08 00:30:00"
issue_id: "模块0-20261207-GEASS01"
status: "已完成"
related_files:
  - "d:/eureka_agent/public/schema/prokaryon/event_envelope.schema.json"
  - "d:/eureka_agent/public/schema/prokaryon/CHANGELOG.md"
  - "d:/eureka_agent/public/schema/CHANGELOG.md"
affected_modules: ["模块0", "模块i"]
---

# Geass 直调登记：event_envelope 1.2.0（question.v2.* + f701 文案清理）

> 本档为 rules-7-a 要求的「Geass 直调单独成文登记」。仅本批、不泛化。

## 一、人类直接授权（原文）

人类 2026-12-07 回答：

> **现在走 s0601；直接授权拉起 Geass 执行。**

授权对象 = `public/schema/prokaryon/event_envelope.schema.json` 的 MINOR 变更；授权绑定本批单次，不复用为长期通行证。

## 二、变更范围（仅 public/，Geass 单写）

1. `event_envelope.schema.json`：
   - `$id` / `version` 1.1.0 → **1.2.0（MINOR）**。
   - `type.enum` 新增：`question.v2.asked` / `question.v2.replied` / `question.v2.rejected`。
   - `allOf` 新增三条 `if type == question.v2.* then data $ref ...`。
   - `definitions` 新增：
     - `question_asked_data`：required `id`、`sessionID`、`questions`；`questions` 为对象数组（`question` 必填；`header` / `options[{label,description}]` / `multiple` 可选）；`tool` 可选 `{callID,messageID}`。
     - `question_replied_data`：required `sessionID`、`requestID`、`answers`（`list[list[str]]`）。
     - `question_rejected_data`：required `sessionID`、`requestID`；`reason` 可选字符串。
   - `tool_call_data.description`：移除「白名单 f701_echo」；改为通用工具调用事实。
   - 顶部 `description` / `$comment` 登记 1.2.0 变更内容与原因。
2. `public/schema/prokaryon/CHANGELOG.md`：追加 1.2.0 条目（版本 / 内容 / 原因 / 影响）。
3. `public/schema/CHANGELOG.md`：追加对应索引条目（若该文件有既有格式，按格式追加）。

## 三、不在范围

- 不改任何代码（`session/*.py` / 桥 / cherry）。
- 不改其他 public 契约。
- 不改 `.eureka/**` / `.trae/**`。
- 不删除历史 CHANGELOG 条目。

## 四、验收

- JSON parse + Draft-07 meta PASS（`Draft7Validator.check_schema`）。
- RED：1.1.0 旧 schema 对 `question.v2.asked` 载荷 REJECT（证明变更是必要的）。
- GREEN：1.2.0 对三类 question 事件合法载荷 ACCEPT；缺必填字段 / 未知 type REJECT。
- 变更后 `type.enum` 与运行时实际发射的 `question.v2.*` 一致；`tool_call_data.description` 不再提 `f701_echo`。
- 测试证据落 run-scoped 目录；回滚方案写明。

## 五、执行

- 执行者：Geass（subagent），单写 `public/**`。
- 拉起方式：人类直接授权直调；不泛化。
- task_id：`ses_daf18c447ffeys7Mnro7r3EXq3`（由主线程从 task 工具结果逐字捕获）。
- 执行结果：已完成 1.1.0 → **1.2.0（MINOR）**；证据 `test_reports/geass_event_envelope_1_2_0/run-20261207T222840Z/`（14/14 PASS，含 RED/GREEN）。
