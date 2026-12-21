# -*- coding: utf-8 -*-
"""B04-F14 全量 K2C oracle（W6-G1a 器械补强）。

原 UNDECIDABLE 根因：core_n=100（核 /session 分页截断）+ 弱 oracle -> K2C=0 非全量。
本探针改为**全量**：直接只读核 sqlite `session` 全表（无分页）vs dev-<offset> agents.db
`agent_session_id` 全表；K2C = core_all - db_all。

判据：PASS = K2C == 0（且枚举收敛自检成立：全表读取，无分页）。
红先证：向 core_all 注入 sentinel 假 id -> K2C 必须 >=1（证明差集非恒 0）。

只读；不改产品/契约/核/桥。经 F40 唯一入口执行。
"""
import argparse, json, os, sqlite3, sys

ROOT = r"D:\eureka_agent"
sys.path.insert(0, os.path.join(ROOT, "test_reports", "f24gb", "live_window"))

CORE_DB = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "opencode-dev.db")


def core_all_sessions():
    con = sqlite3.connect("file:%s?mode=ro" % CORE_DB.replace("\\", "/"), uri=True)
    try:
        return {r[0] for r in con.execute("SELECT id FROM session").fetchall() if r[0]}
    finally:
        con.close()


def cherry_ids(db_path):
    if not os.path.isfile(db_path):
        return None
    con = sqlite3.connect("file:%s?mode=ro" % db_path.replace("\\", "/"), uri=True)
    try:
        return {r[0] for r in con.execute(
            "SELECT agent_session_id FROM sessions WHERE agent_session_id IS NOT NULL AND agent_session_id != ''")}
    finally:
        con.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offset", type=int, default=47)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    from live_ports import resolve
    p = resolve(args.offset)
    cherry_db = p["cherry_db"]
    out_path = args.out or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        "b04_f14_k2c_full_%d.json" % args.offset)

    core = core_all_sessions()
    db = cherry_ids(cherry_db)
    if db is None:
        res = {"case": "B04-F14", "verdict": "BLOCKED", "reason": "cherry_db_missing",
               "cherry_db": cherry_db, "core_all_n": len(core)}
    else:
        diff = sorted(core - db)
        # 器械自检 / 收敛：全表 sqlite 读取（无分页），重复读取计数一致
        core2 = core_all_sessions()
        convergence_ok = (len(core2) == len(core))
        # 红先证：注入 sentinel 必须被 K2C 检出
        sentinel = "ses_SENTINEL_NOT_IN_DB_W6G1A"
        red_diff = sorted((core | {sentinel}) - db)
        red_ok = sentinel in red_diff and len(red_diff) == len(diff) + 1
        # 反向：db 多出核（幽灵）也报告
        db_minus_core = sorted(db - core)
        verdict = "PASS" if (len(diff) == 0 and convergence_ok and red_ok) else "FAIL"
        res = {
            "case": "B04-F14", "offset": args.offset, "cherry_db": cherry_db,
            "core_db": CORE_DB, "core_all_n": len(core), "cherry_db_n": len(db),
            "k2c_n": len(diff), "k2c_sample": diff[:10],
            "db_minus_core_n": len(db_minus_core), "db_minus_core_sample": db_minus_core[:10],
            "convergence_ok": convergence_ok,
            "red_first": {"sentinel_detected": red_ok, "sentinel_k2c_n": len(red_diff)},
            "full_population": True,
            "oracle_note": "sqlite full-table (no /session pagination cap)",
            "verdict": verdict,
        }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print(json.dumps({k: res.get(k) for k in ("case", "verdict", "core_all_n", "cherry_db_n",
                                              "k2c_n", "convergence_ok", "red_first")},
                     ensure_ascii=False))
    return 0 if res.get("verdict") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
