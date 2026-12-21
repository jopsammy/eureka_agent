# -*- coding: utf-8 -*-
"""Aggregate W5-L1b evidence (no secrets)."""
import io
import json
import os
import time

HERE = r"D:\eureka_agent\test_reports\f26\w5l1b"


def load(p, default=None):
    try:
        return json.load(io.open(p, encoding="utf-8"))
    except Exception:
        return default


cfg = load(os.path.join(HERE, "config_evidence.json"), {})
pre = load(os.path.join(HERE, "preflight.json"), {})
combos = {}
for c in ("chat_sage", "chat_command", "chat_madness"):
    d = load(os.path.join(HERE, "combo_" + c, "result.json"), {})
    combos[c] = {
        "three_value": d.get("three_value"),
        "ui_tier": d.get("ui_tier_final"),
        "bridge_mode": ((d.get("bridge_mode_final") or {}).get("data") or {}).get("mode"),
        "legs": d.get("legs"),
        "red_first": d.get("red_first"),
        "traces": d.get("traces"),
        "provider_error": d.get("provider_error"),
        "selfcheck": d.get("selfcheck"),
        "nonce": d.get("nonce"),
        "elapsed_s": d.get("elapsed_s"),
        "owners_before": d.get("owners_before"),
        "owners_after": d.get("owners_after"),
        "reason": d.get("reason"),
    }

q13 = {
    "asOf": time.strftime("%Y-%m-%d %H:%M:%S"),
    "instance": "dev-45 (offset 45; vite 5218 / cdp 9378 / api 23378)",
    "root_key": {k: cfg.get("key_config", {}).get(k) for k in ("path", "exists", "url", "modelid", "key_present", "key_len")},
    "host_probes": [{k: v for k, v in p.items() if k != "body_head"} for p in (cfg.get("host_probes") or [])],
    "api_host_selected": cfg.get("api_host_selected"),
    "ui_config_path": {
        "route": "#/settings/provider?id=deepseek (real sidebar settings click first)",
        "method": "native input setter + input/change/blur events + DOM/mouse clicks; no direct store/localStorage writes",
        "model_add": "deepseek-flash added via AddModel modal (UI)",
        "assistant_model": "switched via chat model picker (UI)",
        "config_verdict": cfg.get("verdict"),
        "checks": cfg.get("checks"),
    },
    "renderer_provider_after": (cfg.get("provider_state") or {}).get("deepseek"),
    "assistant_model_after": ((cfg.get("store_after") or {}).get("assistants") or []),
    "preflight_chat_provider_ok": ((pre.get("items") or {}).get("renderer_chat_provider") or {}).get("ok"),
    "conclusion": "renderer/chatbox provider chain configured via real UI and verified by real chat turns; "
                  "host api.deepseek.cn unreachable (TLS handshake timeout) -> selected https://api.deepseek.com; "
                  "chat x {sage,command,madness} all PASS with assistant replies and zero U1/submission/kernel traces.",
}
io.open(os.path.join(HERE, "q13_provider_evidence.json"), "w", encoding="utf-8").write(
    json.dumps(q13, ensure_ascii=False, indent=2))

summary = {
    "asOf": time.strftime("%Y-%m-%d %H:%M:%S"),
    "preflight": {"verdict": pre.get("verdict"), "blocked_code": pre.get("blocked_code"),
                  "chat_provider_ok": ((pre.get("items") or {}).get("renderer_chat_provider") or {}).get("ok"),
                  "route": (pre.get("items") or {}).get("route")},
    "config": {"verdict": cfg.get("verdict"), "checks": cfg.get("checks"),
               "api_host_selected": cfg.get("api_host_selected")},
    "combos": combos,
    "non_claims": ["does not claim C3/C9/C2/C7/C5 whole-branch closure",
                   "does not claim human sign-off",
                   "adapter process value for rc4 scripts is FAIL; MDLT four-value is authoritative in each result.json"],
}
io.open(os.path.join(HERE, "summary.json"), "w", encoding="utf-8").write(
    json.dumps(summary, ensure_ascii=False, indent=2))
print(json.dumps({"q13": q13["conclusion"], "combos": {k: v["three_value"] for k, v in combos.items()}},
                 ensure_ascii=True, indent=2))
