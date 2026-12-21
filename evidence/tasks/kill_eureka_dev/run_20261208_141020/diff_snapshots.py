#!/usr/bin/env python3
"""diff_snapshots.py before.json after.json — 语义 diff（忽略 ts），证明未触碰 live 共享栈。"""
import json
import sys


def load(p):
    with open(p, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def sig(v):
    if not v.get("exists", True):
        return ("gone",)
    return (v.get("name"), round(float(v.get("create_time", 0)), 3))


def main():
    before = load(sys.argv[1])
    after = load(sys.argv[2])
    diffs = []

    if before.get("port_owners") != after.get("port_owners"):
        diffs.append({"field": "port_owners", "before": before.get("port_owners"),
                      "after": after.get("port_owners")})

    for side in ("key_procs", "port_owner_sigs"):
        b = before.get(side) or {}
        a = after.get(side) or {}
        for pid in sorted(set(b) | set(a), key=lambda x: int(x)):
            bs, as_ = sig(b.get(pid, {})), sig(a.get(pid, {}))
            if bs != as_:
                diffs.append({"field": side, "pid": pid, "before": bs, "after": as_})

    out = {"identical": not diffs, "differences": diffs}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if not diffs else 2


if __name__ == "__main__":
    sys.exit(main())
