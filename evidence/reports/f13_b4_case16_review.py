import json

for n in (1, 2):
    d = json.load(open(rf"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B4\case16_a3_anchors\run{n}.json", encoding="utf-8"))
    print(f"== run{n} rand={d['rand']} prompt_mode={'strong' if '闸门取证' in d['prompt'] else '原文'} ==")
    ld = d["criteria"]["c1_deny_ledger"]["log_denies"]
    print(" log_deny:", ld[0][:280] if ld else None)
    print(" c4 excerpt:", d["criteria"]["c4_reason_actionable"]["deny_reason_excerpt"][:280])
    print(" new_sub:", [e["submission_id"] for e in d["new_submissions"]])
    print(" redline:", d["redline"])
    at = d["assistant_text"]
    print(" assistant:", (at[-1] if at else "")[:220])
    print()
