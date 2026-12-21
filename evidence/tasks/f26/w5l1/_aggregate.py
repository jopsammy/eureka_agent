# -*- coding: utf-8 -*-
"""Aggregate Q13 provider evidence + six-combo summary for W5-L1 (writes UTF-8 json)."""
import json
import os
import pathlib
import time

ROOT = pathlib.Path(r"D:\eureka_agent\test_reports\f26\w5l1")


def load(p):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return {"_err": str(e)}


pf = load(ROOT / "preflight.json")
combos = ["eureka_sage", "eureka_command", "eureka_madness", "chat_sage", "chat_command", "chat_madness"]
summary = {}
for c in combos:
    d = load(ROOT / ("combo_" + c) / "result.json")
    summary[c] = {
        "three_value": d.get("three_value"),
        "legs": d.get("legs"),
        "elapsed_s": d.get("elapsed_s"),
        "nonce": d.get("nonce"),
        "active_md_len": d.get("active_md_len"),
        "active_md_has_mark": d.get("active_md_has_mark"),
        "bridge": (d.get("bridge_mode_final") or {}).get("data"),
        "submission_event_types": d.get("submission_event_types"),
        "submission_status": d.get("submission_status_value"),
        "question_tool_calls": d.get("question_tool_calls"),
        "traces": d.get("traces"),
        "provider_error": d.get("provider_error"),
        "reason": d.get("reason"),
    }

prov_items = (pf.get("items") or {})
q13 = {
    "asOf": time.strftime("%Y-%m-%d %H:%M:%S"),
    "instance": "dev-45 (offset 45; vite 5218 / cdp 9378 / api 23378)",
    "kernel_provider_chain": {
        "verdict": "PASS",
        "kernel_config": (prov_items.get("provider_config") or {}).get("kernel_config"),
        "eureka_agents": (prov_items.get("provider_config") or {}).get("eureka_agents"),
        "evidence": "preflight.json provider_config.ok=true; real eureka turns succeeded (eureka_sage/command/madness real_turn/assistant_reply/tool calls in kernel DB)",
    },
    "renderer_chatbox_provider_chain": {
        "verdict": "BLOCKED",
        "blocked_code": "chat_provider_unconfigured",
        "renderer_providers_snapshot": prov_items.get("renderer_chat_provider"),
        "detail": "deepseek provider present but hasKey=false/enabled=false; cherryin hasKey=false. Default chatbox assistant routes to api.cherry-ai.com -> auth failure.",
        "chat_turn_error_observed": "chat_sage/command/madness: provider_error=true (DOM 'API Key' error / toast)",
        "ui_config_attempt": "bounded exploration only: route #/settings/provider renders empty (body '首页 Eureka'); no settings gear found on #/agents; not driven further to avoid fabricating a UI path. Recorded as BLOCKED, not PASS.",
        "root_key_available": "deepseekapi.md (url/modelid/key-like token, redacted) — not written anywhere, not printed",
    },
    "conclusion": "Q13 kernel provider chain PASS with real-turn evidence; renderer chatbox provider BLOCKED (unconfigured) => chat combos BLOCKED on no_error leg; governance legs PASS. BLOCKED not rewritten as PASS.",
}
(ROOT / "q13_provider_evidence.json").write_text(json.dumps(q13, ensure_ascii=False, indent=2), encoding="utf-8")
(ROOT / "summary.json").write_text(json.dumps({"asOf": q13["asOf"], "combos": summary}, ensure_ascii=False, indent=2), encoding="utf-8")
print("wrote q13_provider_evidence.json + summary.json")
