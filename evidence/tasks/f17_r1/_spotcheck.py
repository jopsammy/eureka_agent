import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
for tag in ["A1", "B1", "B2"]:
    d = json.load(open(rf"D:\eureka_agent\test_reports\f17_r1\run_{tag}.json", encoding="utf-8"))
    rs = d.get("rounds") or []
    done = [r for r in rs if r.get("t_done_s") is not None]
    tps = [(r.get("present") or {}).get("t_first_present_ms") for r in rs]
    muts = [(r.get("present") or {}).get("t_fire_to_mut_ms") for r in rs]
    rl = [r.get("reply_len") for r in rs]
    sub = [(r.get("sub_seen"), (r.get("end_snap") or {}).get("subBlocks")) for r in rs]
    walls = [r.get("wall_s") for r in rs]
    fr = [(r.get("present") or {}).get("frames_n") for r in rs]
    a = d.get("asserts") or {}
    print(f"{tag}: rounds={len(rs)} done={len(done)} window={a.get('window_s')} raf={a.get('raf_health_ok')} anom={len(d.get('anomalies', []))}")
    print("  t_first_present_ms:", [round(x) if x is not None else None for x in tps])
    print("  fire_to_mut_ms   :", [round(x) if x is not None else None for x in muts])
    print("  reply_len        :", rl)
    print("  frames_n         :", fr)
    print("  sub_seen/blocks  :", sub)
    print("  wall_s           :", walls)
