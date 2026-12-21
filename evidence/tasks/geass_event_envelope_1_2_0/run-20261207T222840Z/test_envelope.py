# -*- coding: utf-8 -*-
"""event_envelope 1.2.0 契约测试（Geass 落盘自检，红先证两跑制）。

用例：
- PARSE  : 新 schema JSON parse PASS
- META   : Draft7Validator.check_schema PASS
- RED    : 1.1.0 旧 schema 对 question.v2.asked 合法载荷 -> REJECT（证明变更必要，非恒真）
- GREEN  : 1.2.0 对 question.v2.asked / replied / rejected 合法载荷 -> ACCEPT
- REJECT : 缺 questions / 缺 answers / 未知 type -> REJECT
- REG    : 既有事件（message.user）在 1.2.0 仍 ACCEPT（未破坏）
- RUNTIME: type.enum 的 question.v2.* 与 question_runtime.py 实际发射一致
- TEXT   : tool_call_data.description 不再含 f701_echo
退出码：全部符合预期 = 0，否则 = 1。
"""
import json
import re
import sys
from pathlib import Path

from jsonschema import Draft7Validator

RUN = Path(__file__).resolve().parent
PUB_NEW = Path(r"D:\eureka_agent\public\schema\prokaryon\event_envelope.schema.json")
OLD_SCHEMA = RUN / "pre" / "event_envelope.1.1.0.schema.json"
RUNTIME = Path(r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session\question_runtime.py")

SES = "ses_abcdefghijklmnopqrstuvwx"
QUE = "que_abcdefghijklmnopqrstuvwx"
EVT = "evt_abcdefghijklmnopqrstuvwx"
MSG = "msg_abcdefghijklmnopqrstuvwx"


def envelope(type_, data):
    return {
        "event_id": EVT,
        "aggregate_id": SES,
        "seq": 0,
        "type": type_,
        "data": data,
        "durable": True,
        "causation_id": None,
        "correlation_id": None,
        "fencing_token": 1,
        "schema_version": 1,
        "appended_at_ms": 1234567890,
    }


ASKED = envelope("question.v2.asked", {
    "id": QUE,
    "sessionID": SES,
    "questions": [
        {"question": "选 A 还是 B？", "header": "选择",
         "options": [{"label": "A", "description": "选项 A"}, {"label": "B"}],
         "multiple": False},
    ],
    "tool": {"callID": "call_1", "messageID": MSG},
})
REPLIED = envelope("question.v2.replied", {
    "sessionID": SES, "requestID": QUE, "answers": [["A"]],
})
REJECTED = envelope("question.v2.rejected", {
    "sessionID": SES, "requestID": QUE, "reason": "rejected",
})
REJECTED_NOREASON = envelope("question.v2.rejected", {
    "sessionID": SES, "requestID": QUE,
})
MISSING_QUESTIONS = envelope("question.v2.asked", {"id": QUE, "sessionID": SES})
MISSING_ANSWERS = envelope("question.v2.replied", {"sessionID": SES, "requestID": QUE})
UNKNOWN_TYPE = envelope("question.v2.unknown", {"foo": 1})
LEGACY_USER = envelope("message.user", {
    "message_id": MSG, "role": "user", "text": "hi", "parts": None, "delivery": "steer",
})

results = []


def record(name, ok, detail):
    results.append({"name": name, "ok": bool(ok), "detail": detail})
    print(("[PASS] " if ok else "[FAIL] ") + name + " :: " + detail)


def validate(validator, payload):
    errors = sorted(validator.iter_errors(payload), key=lambda e: list(e.path))
    return errors


def main():
    # PARSE + META
    try:
        new_schema = json.loads(PUB_NEW.read_text(encoding="utf-8"))
        record("PARSE", True, "new schema json parse ok")
    except Exception as exc:  # noqa: BLE001
        record("PARSE", False, f"{type(exc).__name__}: {exc}")
        return finish()
    try:
        Draft7Validator.check_schema(new_schema)
        record("META", True, "Draft7Validator.check_schema ok")
    except Exception as exc:  # noqa: BLE001
        record("META", False, f"{type(exc).__name__}: {exc}")
        return finish()

    old_schema = json.loads(OLD_SCHEMA.read_text(encoding="utf-8"))
    old_v = Draft7Validator(old_schema)
    new_v = Draft7Validator(new_schema)

    # RED：旧 1.1.0 必须拒绝 question.v2.asked
    old_err = validate(old_v, ASKED)
    record("RED_old_rejects_asked", len(old_err) > 0,
           f"old 1.1.0 validator errors={len(old_err)}; first={old_err[0].message[:80] if old_err else 'NONE'}")

    # GREEN：1.2.0 接受三类合法载荷
    for name, payload in (("GREEN_asked", ASKED), ("GREEN_replied", REPLIED),
                          ("GREEN_rejected", REJECTED),
                          ("GREEN_rejected_noreason", REJECTED_NOREASON)):
        errs = validate(new_v, payload)
        record(name, len(errs) == 0,
               "accepted" if not errs else f"unexpected reject: {errs[0].message[:100]}")

    # REJECT：非法载荷必须拒绝
    for name, payload in (("REJECT_missing_questions", MISSING_QUESTIONS),
                          ("REJECT_missing_answers", MISSING_ANSWERS),
                          ("REJECT_unknown_type", UNKNOWN_TYPE)):
        errs = validate(new_v, payload)
        record(name, len(errs) > 0,
               f"rejected errors={len(errs)}; first={errs[0].message[:80] if errs else 'NONE'}")

    # REG：既有事件不被破坏
    errs = validate(new_v, LEGACY_USER)
    record("REG_message_user", len(errs) == 0,
           "accepted" if not errs else f"unexpected reject: {errs[0].message[:100]}")

    # RUNTIME：enum 的 question.v2.* 与实际发射一致
    rt_text = RUNTIME.read_text(encoding="utf-8")
    rt_types = sorted(set(re.findall(r"question\.v2\.[a-z]+", rt_text)))
    enum_types = sorted(x for x in new_schema["properties"]["type"]["enum"] if x.startswith("question.v2"))
    record("RUNTIME_enum_consistency", rt_types == enum_types,
           f"runtime={rt_types} enum={enum_types}")

    # TEXT：tool_call_data.description 不再含 f701_echo
    tool_desc = new_schema["definitions"]["tool_call_data"]["description"]
    record("TEXT_tool_desc_no_f701_echo", "f701_echo" not in tool_desc,
           f"desc_len={len(tool_desc)} contains_f701_echo={'f701_echo' in tool_desc}")

    # 版本与 $id
    record("VERSION", new_schema.get("version") == "1.2.0"
           and new_schema.get("$id") == "urn:eureka:prokaryon:event_envelope:1.2.0",
           f"version={new_schema.get('version')} $id={new_schema.get('$id')}")

    return finish()


def finish():
    passed = all(r["ok"] for r in results)
    out = RUN / "results.json"
    out.write_text(json.dumps({"all_pass": passed, "results": results},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nRESULT: {'ALL PASS' if passed else 'FAIL'} ({sum(r['ok'] for r in results)}/{len(results)})")
    print(f"evidence: {out}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
