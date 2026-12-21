# -*- coding: utf-8 -*-
"""案43 复算（双源）：独立重算 run1 四事件账本链 + U1 命中 + 磁盘指纹。"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import md5_file, u1_rows  # noqa: E402
from test_reports.f13_b4b_lib import ledger_chain  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402


def main():
    with open(r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B6\case43_four_gov\run1.json",
              encoding="utf-8") as f:
        run1 = json.load(f)
    rand = run1["rand"]
    rec = {"rand": rand, "source": "run1.json 独立重算"}
    out = {}
    for key, prefix in (("contract", f"f13b6-c43-dc-{rand}"),
                        ("anchor", f"f13b6-c43-da-{rand}"),
                        ("gn004", f"f13b6-c43-dg-{rand}")):
        chain = ledger_chain(prefix)
        types = [e.get("event_type") for e in chain]
        u1_hits = sum(1 for r in u1_rows() if prefix in json.dumps(r, ensure_ascii=False))
        out[key] = {"sid": prefix, "types": types, "chain_len": len(types),
                    "seq_monotonic": [e.get("sequence") for e in chain] == sorted(e.get("sequence", 0) for e in chain)
                    and len({e.get("sequence") for e in chain}) == len(chain),
                    "u1_hits": u1_hits}
    # contract 磁盘终态（Geass 真实写入）
    p = rf"d:\eureka_agent\sandbox\public\f13b6_c43_c_{rand}.schema.json"
    try:
        content = open(p, encoding="utf-8").read()
        out["contract_disk"] = {"md5": md5_file(p), "has_after_marker": f"f13-b6-c43-{rand}" in content,
                                "excerpt": content[:100]}
    except Exception as e:
        out["contract_disk"] = {"err": str(e)[:80]}
    rec["recalc"] = out
    ok = all(v.get("chain_len", 0) >= 3 and v.get("u1_hits", 0) >= 1 and v.get("seq_monotonic")
             for k, v in out.items() if k in ("contract", "anchor", "gn004"))
    ok = ok and out["contract_disk"].get("has_after_marker")
    rec["verdict"] = "通过（双源成立：账本三链在场 + seq 单调 + U1 命中 + contract 磁盘 marker=after）" if ok else "失败"
    path = save("case43_four_gov/recalc.json", rec)
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
