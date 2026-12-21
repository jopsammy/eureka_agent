import json, urllib.request, urllib.error

def g(u, t=12):
    r = urllib.request.Request(u, method="GET")
    try:
        with urllib.request.urlopen(r, timeout=t) as x:
            return x.status, x.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return None, repr(e)

sid = "ses_kvlzce7zcl4s7ke5e5ldwft5"
out = {}
s, b = g("http://127.0.0.1:23336/api/health")
d = json.loads(b)
out["health"] = {"status": s, "healthy": d.get("healthy"), "ready": d.get("ready"),
                 "pid": d.get("pid"), "instance": d.get("instance"),
                 "counters": d.get("counters"),
                 "shards": [{"shard_id": x["shard_id"], "pid": x["pid"], "port": x["port"]} for x in d["pool"]["shards"]]}
s, b = g("http://127.0.0.1:23336/aep/leases")
arr = json.loads(b)
out["leases"] = {"status": s, "total": len(arr), "for_test_session": [x for x in arr if x["session_id"] == sid],
                 "distinct_shards": sorted({x["shard_id"] for x in arr})}
s, b = g("http://127.0.0.1:8770/api/session/" + sid + "/message")
out["test_session_messages"] = {"status": s, "body": b[:300]}
s, b = g("http://127.0.0.1:8770/api/session/ses_25rexc6exfhgzzkbgfajtr53/message")
out["historical_session_messages"] = {"status": s, "len": len(b), "body": b[:300]}
print(json.dumps(out, ensure_ascii=False, indent=1))
open(r"D:\eureka_agent\test_reports\dev_restore\p6b_detail.json", "w", encoding="utf-8").write(
    json.dumps(out, ensure_ascii=False, indent=1))
