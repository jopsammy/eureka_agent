"""收口后 UI 消散复采（badge 计数 + 卡列表）。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import dom_snapshot, save  # noqa: E402

out = []
for i in range(3):
    snap = dom_snapshot()
    out.append({"attempt": i + 1, "ts": time.strftime("%H:%M:%S"),
                "badges": [b[:100] for b in snap["badges"]],
                "cards_n": len(snap["u6_card_texts"]),
                "cards_head": [t[:60] for t in snap["u6_card_texts"]]})
    print(json.dumps(out[-1], ensure_ascii=False))
    if i < 2:
        time.sleep(30)
save("case19_adjudication/closeout_ui_recheck.json", out)
