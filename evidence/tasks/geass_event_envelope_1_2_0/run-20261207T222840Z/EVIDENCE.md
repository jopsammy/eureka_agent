# event_envelope 1.2.0 落盘证据（Geass 直调，run-scoped）

- run_id: `run-20261207T222840Z`
- issue_id: `模块0-20261207-GEASS01`
- 契约: `public/schema/prokaryon/event_envelope.schema.json` 1.1.0 → **1.2.0（MINOR）**
- 授权: 人类 2026-12-07「现在走 s0601；直接授权拉起 Geass 执行。」（仅本批、不泛化）

## 复算命令

```powershell
python "D:\eureka_agent\test_reports\geass_event_envelope_1_2_0\run-20261207T222840Z\test_envelope.py"
```

退出码 0 = 全部符合预期；1 = 有断言不符。

## 结果（14/14 PASS）

| 用例 | 期望 | 实测 |
|---|---|---|
| PARSE / META | JSON parse + Draft-07 meta | PASS |
| RED_old_rejects_asked | 1.1.0 对 `question.v2.asked` REJECT | REJECT（enum 不含，errors=1） |
| GREEN_asked / replied / rejected / rejected_noreason | 1.2.0 ACCEPT | ACCEPT |
| REJECT_missing_questions / missing_answers / unknown_type | REJECT | REJECT |
| REG_message_user | 既有事件仍 ACCEPT | ACCEPT |
| RUNTIME_enum_consistency | enum 与 `question_runtime.py` 发射集合一致 | 一致（3/3） |
| TEXT_tool_desc_no_f701_echo | tool_call_data.description 无 f701_echo | 无 |
| VERSION | version=1.2.0 / $id 1.2.0 | 一致 |

## 文件与哈希

见 `pre_snapshot.json`（改前/改后 SHA-256 + `pre/` 快照副本）。

## 回滚

按 `pre/event_envelope.1.1.0.schema.json` 恢复 schema；撤销族内 `schema/prokaryon/CHANGELOG.md` 与根 `schema/CHANGELOG.md` 的 2026-12-07 条目；不删历史条目。
