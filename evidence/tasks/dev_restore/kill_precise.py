import json, os, sys, time
import psutil

def kill_one(pid, label, expect_ct=None, expect_match=None):
    try:
        p = psutil.Process(pid)
    except psutil.NoSuchProcess:
        return {"pid": pid, "label": label, "result": "ALREADY_GONE"}
    info = {"pid": pid, "label": label}
    try:
        info["name"] = p.name()
        info["ppid"] = p.ppid()
        info["create_time"] = p.create_time()
        info["cmdline"] = " ".join(p.cmdline())[:220]
    except Exception as e:
        info["inspect_err"] = str(e)
    if expect_ct is not None and abs(info.get("create_time", 0) - expect_ct) > 1.0:
        info["result"] = "ABORT_PID_REUSED"
        return info
    if expect_match and expect_match.lower() not in (info.get("cmdline") or "").lower():
        info["result"] = "ABORT_IDENTITY_MISMATCH"
        return info
    try:
        p.kill()
        info["sent"] = "kill(single-pid, no /T)"
    except Exception as e:
        info["send_err"] = str(e)
    deadline = time.time() + 10.0
    while time.time() < deadline:
        if not psutil.pid_exists(pid):
            info["result"] = "GONE"
            return info
        try:
            if psutil.Process(pid).status() == psutil.STATUS_ZOMBIE:
                info["result"] = "ZOMBIE"
                return info
        except psutil.NoSuchProcess:
            info["result"] = "GONE"
            return info
        time.sleep(0.25)
    info["result"] = "STILL_ALIVE"
    return info

def main():
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    out = []
    for item in spec["order"]:
        r = kill_one(item["pid"], item.get("label", ""), item.get("create_time"), item.get("match"))
        out.append(r)
        print(json.dumps(r, ensure_ascii=False))
        if r["result"] in ("ABORT_PID_REUSED", "ABORT_IDENTITY_MISMATCH"):
            print("!!! HARD STOP: identity guard tripped")
            json.dump(out, open(spec["out"], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            sys.exit(3)
    time.sleep(1.0)
    alive = [i["pid"] for i in spec["order"] if psutil.pid_exists(i["pid"])]
    print("ALIVE_AFTER:", alive)
    json.dump({"kills": out, "alive_after": alive},
              open(spec["out"], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(0 if not alive else 4)

main()
