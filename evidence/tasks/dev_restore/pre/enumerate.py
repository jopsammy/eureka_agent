import json, os, sys, hashlib, subprocess, time
import psutil

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)))
PORTS = [5232, 9392, 23392, 5251, 9411, 23411, 23336, 8770, 8823, 4096, 23333, 2926, 5173+78, 9333+78, 23333+78]

def sha(p):
    try:
        with open(p, 'rb') as f:
            return hashlib.sha256(f.read()).hexdigest()
    except Exception as e:
        return "ERR:" + str(e)

def ports_table():
    rows = []
    for c in psutil.net_connections(kind='inet'):
        if c.laddr and c.laddr.port in PORTS:
            rows.append({
                "port": c.laddr.port,
                "laddr": f"{c.laddr.ip}:{c.laddr.port}",
                "status": c.status,
                "pid": c.pid,
                "pid_exists": (c.pid is not None and psutil.pid_exists(c.pid)),
            })
    rows.sort(key=lambda r: (r["port"], r["status"]))
    return rows

def proc_info(pid):
    try:
        p = psutil.Process(pid)
        return {
            "pid": pid,
            "ppid": p.ppid(),
            "name": p.name(),
            "create_time": p.create_time(),
            "alive": True,
            "cmdline": " ".join(p.cmdline())[:400],
        }
    except Exception as e:
        return {"pid": pid, "alive": False, "err": str(e)}

def descendants(root):
    out = []
    try:
        p = psutil.Process(root)
        for c in p.children(recursive=True):
            out.append(c.pid)
    except Exception as e:
        return out, str(e)
    return out, None

def main():
    res = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "pid": os.getpid()}
    res["mem"] = {k: round(v/1024/1024, 1) for k, v in psutil.virtual_memory()._asdict().items() if k in ("total", "available", "used", "percent")}
    res["mem"]["avail_mb"] = round(psutil.virtual_memory().available/1024/1024, 1)

    seeds = [24292, 5160, 22648, 10120, 23912, 11792, 2620, 24360, 9812, 37080, 26536, 41608,
             27316, 31352, 31244, 30812, 21372, 21680, 28700, 27592,
             10508, 21948, 24384, 17216, 28632]
    res["seeds"] = {str(p): proc_info(p) for p in seeds}
    res["desc_A"] = descendants(24292)
    res["desc_B"] = descendants(27316)
    res["desc_kernel"] = descendants(10508)
    res["desc_bridge"] = descendants(37080)
    res["ports"] = ports_table()

    eureka_procs = []
    for p in psutil.process_iter(['pid','ppid','name','cmdline','create_time']):
        try:
            cl = " ".join(p.info['cmdline'] or [])
        except Exception:
            continue
        low = cl.lower()
        if 'eureka_agent' in low or 'start_dev' in low or '模块' in cl:
            eureka_procs.append({"pid": p.info['pid'], "ppid": p.info['ppid'],
                                 "name": p.info['name'],
                                 "create_time": p.info['create_time'],
                                 "cmdline": cl[:300]})
    eureka_procs.sort(key=lambda x: (x['create_time'], x['pid']))
    res["eureka_procs"] = eureka_procs

    lease = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\kernel_instance.json"
    res["lease_path"] = lease
    res["lease_exists"] = os.path.exists(lease)
    if os.path.exists(lease):
        res["lease_sha256"] = sha(lease)
        try:
            res["lease_raw"] = open(lease, 'r', encoding='utf-8').read()
        except Exception as e:
            res["lease_raw"] = "ERR:" + str(e)
        try:
            lj = json.loads(res["lease_raw"])
            res["lease_pid_exists"] = psutil.pid_exists(lj.get("pid", -1))
        except Exception as e:
            res["lease_parse_err"] = str(e)

    bridge_lease = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge_instance.json"
    res["bridge_lease_path"] = bridge_lease
    res["bridge_lease_exists"] = os.path.exists(bridge_lease)
    if os.path.exists(bridge_lease):
        res["bridge_lease_sha256"] = sha(bridge_lease)
        try:
            res["bridge_lease_raw"] = open(bridge_lease, 'r', encoding='utf-8').read()
        except Exception as e:
            res["bridge_lease_raw"] = "ERR:" + str(e)

    tr = r"D:\eureka_agent\test_reports"
    projs = []
    if os.path.isdir(tr):
        for n in sorted(os.listdir(tr)):
            if n.startswith("runtime_ports") and n.endswith(".json"):
                fp = os.path.join(tr, n)
                rec = {"file": n, "sha256": sha(fp)}
                try:
                    d = json.load(open(fp, 'r', encoding='utf-8'))
                    rec["pid"] = d.get("pid")
                    rec["pid_exists"] = psutil.pid_exists(d.get("pid")) if isinstance(d.get("pid"), int) else False
                    for k in ("offset", "tag", "vitePort", "cdpPort", "apiPort"):
                        if k in d:
                            rec[k] = d[k]
                    rec["keys"] = list(d.keys())
                except Exception as e:
                    rec["err"] = str(e)
                projs.append(rec)
    res["projections_total"] = len(projs)
    res["projections_alive"] = [p for p in projs if p.get("pid_exists")]
    res["projections_dead"] = [p for p in projs if not p.get("pid_exists")]
    res["projections"] = projs

    with open(os.path.join(OUT, "snapshot_pre.json"), 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)

    print("=== MEM ===")
    print(res["mem"])
    print("=== SEEDS ===")
    for k, v in res["seeds"].items():
        print(k, v.get("alive"), v.get("ppid"), v.get("name"), "|", (v.get("cmdline") or v.get("err") or "")[:150])
    print("=== DESC A(24292) ===", res["desc_A"])
    print("=== DESC B(27316) ===", res["desc_B"])
    print("=== DESC KERNEL(10508) ===", res["desc_kernel"])
    print("=== DESC BRIDGE(37080) ===", res["desc_bridge"])
    print("=== PORTS ===")
    for r in res["ports"]:
        print(r)
    print("=== EUREKA PROCS (%d) ===" % len(eureka_procs))
    for r in eureka_procs:
        print(r["pid"], "<-", r["ppid"], r["name"], "|", r["cmdline"][:160])
    print("=== LEASE ===", res["lease_exists"], res.get("lease_sha256"))
    print(res.get("lease_raw", "")[:800])
    print("lease_pid_exists:", res.get("lease_pid_exists"))
    print("=== BRIDGE LEASE ===", res["bridge_lease_exists"])
    print(res.get("bridge_lease_raw", "")[:600])
    print("=== PROJECTIONS total=%d alive=%d dead=%d ===" % (res["projections_total"], len(res["projections_alive"]), len(res["projections_dead"])))
    for p in res["projections_alive"]:
        print("ALIVE:", p["file"], p.get("pid"), p.get("pid_exists"))

main()
