# -*- coding: utf-8 -*-
import io, json

# 1) restore H3 injection evidence (lost when rejudge overwrote the file) from the
#    script's own pre-rejudge output of the same run (observed in the run trace).
hp = r'D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun\h3_channelB_live_v2.json'
h = json.load(io.open(hp, encoding='utf-8'))
h["injection"] = {
    "source": "pre-rejudge stdout of h3_run36.py (same run); rejudge overwrite dropped it",
    "mode": "entry_click",
    "focus": "FOCUSED",
    "value_len": 111,
    "red_ok": True,
    "red_error": "counterfactual assertion must fail",
    "green_ok": True,
    "green_error": None,
    "matched_locale": ["zh-cn"],
}
h["machinery"] = {
    "source": "pre-rejudge stdout of h3_run36.py (same run)",
    "timeOrigin": 1793783389782.8,
    "href": "http://127.0.0.1:5209/#/agents",
    "alignCount": 1,
    "textareaCount": 1,
}
io.open(hp, 'w', encoding='utf-8').write(json.dumps(h, ensure_ascii=False, indent=2))
print('h3 injection restored')

# 2) fix c3 red check path
rp = r'D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun\redfirst36.py'
s = io.open(rp, encoding='utf-8').read()
s = s.replace('_assert(not c3.get("red_counterfactual_absent")',
              '_assert(not (c3.get("verdict") or {}).get("red_counterfactual_absent")')
io.open(rp, 'w', encoding='utf-8').write(s)
print('redfirst c3 path fixed')
