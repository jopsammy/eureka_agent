import sys, os, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
import _after_measure as M

ERR = ["无法连接", "fetch failed", "前往设置", "已按中断结算", "收到终态", "检查网络或代理设置"]


def last_asst(c):
    return c.evaluate(r"""(() => {
      const a=document.querySelectorAll('.message.message-assistant');
      const l=a[a.length-1]; return l?(l.innerText||''):'';
    })()""") or ""


def classify(txt):
    hit = [k for k in ERR if k in (txt or "")]
    return {"is_error": bool(hit), "hit": hit, "len": len(txt or ""),
            "head": (txt or "")[:80].replace("\n", " "),
            "tail": (txt or "")[-60:].replace("\n", " ")}


def one(c, prompt, tag, cherry):
    t = M.run_turn(c, prompt, 0, 55, tag, cherry, max_no_output=20)
    txt = last_asst(c)
    t["_dom_tail"] = txt[-160:]
    t["_class"] = classify(txt)
    t["_first_answer"] = t["first_answer_ms"]
    return t


c = M.connect_agents()
M.install(c)

# health
try:
    import urllib.request
    h = json.load(urllib.request.urlopen('http://127.0.0.1:8770/healthz', timeout=5))['data']
    health = {"kernelChannel": h.get("kernelChannel"), "kernelBaseUrl": h.get("kernelBaseUrl")}
except Exception as e:
    health = {"err": str(e)[:120]}

ns = M.new_session(c)
print(json.dumps({"new_session_switched": ns.get("switched"), "sid": ns.get("sid_after"), "health": health}, ensure_ascii=False))
cherry = (ns.get("sid_after") or "").replace("session-item-", "")

time.sleep(0.8)
t1 = one(c, M.PROMPTS[0], "probe2_cold1", cherry)
print(json.dumps({"turn": "cold_first", "success": t1["success"], "first_answer": t1["first_answer_ms"],
                  "class": t1["_class"]}, ensure_ascii=False))
time.sleep(1.0)
t2 = one(c, M.PROMPTS[1], "probe2_warm2", cherry)
print(json.dumps({"turn": "warm_2nd", "success": t2["success"], "first_answer": t2["first_answer_ms"],
                  "class": t2["_class"]}, ensure_ascii=False))
time.sleep(1.0)
t3 = one(c, M.PROMPTS[2], "probe2_warm3", cherry)
print(json.dumps({"turn": "warm_3rd", "success": t3["success"], "first_answer": t3["first_answer_ms"],
                  "class": t3["_class"]}, ensure_ascii=False))
c.close()
