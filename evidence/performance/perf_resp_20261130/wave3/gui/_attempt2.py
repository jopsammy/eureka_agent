import sys, os, json, time, datetime, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cdp import CDP
import _run_gui as RG

OUT = os.path.dirname(os.path.abspath(__file__))

def kernel_ok():
    try:
        h = json.load(urllib.request.urlopen('http://127.0.0.1:8770/healthz', timeout=5))['data']
        return h.get('kernelChannel') == 'up'
    except Exception:
        return False

print("kernel_ok_before", kernel_ok())
c = CDP().connect(); c.send("Runtime.enable"); c.send("Page.enable")
# click add session
r = c.evaluate(r"""(() => {
  const b=Array.from(document.querySelectorAll('button')).find(x=>(x.innerText||'').includes('添加会话'));
  if(!b) return 'nobtn'; b.click(); return 'clicked';
})()""")
print("add", r)
time.sleep(1.2)
pre = json.loads(c.evaluate(r"""(() => {
  const sw=document.querySelector('[role=switch]');
  return JSON.stringify({to:performance.timeOrigin,eurekaSwitch:sw?sw.getAttribute('aria-checked'):null,
    textarea:!!document.querySelector('textarea'),
    user:document.querySelectorAll('.message.message-user').length,
    asst:document.querySelectorAll('.message.message-assistant').length});
})()"""))
print("pre", json.dumps(pre, ensure_ascii=False))

prompt = "请用三点简要说明：长程实践的 agent 为什么需要独立的治理层，而不是把治理写进提示词。每点一到两句话，最后用一句话总结。"
t1 = RG.run_turn(c, prompt, 65, "w3_t1", do_shots=True)
print("T1", json.dumps({k:t1[k] for k in ("local_echo_render_ms","first_assistant_visible_ms","saw_growth","reload_detected","sample_count","elapsed_s","shots")}, ensure_ascii=False))
print("T1_end", json.dumps(t1["end_state"], ensure_ascii=False))

res = {"pre": pre, "kernel_ok_before": kernel_ok(), "turn1": t1, "collected_at": datetime.datetime.now().isoformat(timespec="seconds")}

if t1["saw_growth"] and t1["first_assistant_visible_ms"] is not None:
    # P0 tool turn
    prompt2 = "请用 bash 执行只读命令 `echo EUREKA_GUI_P0_OK`，把输出原样贴出来。"
    t2 = RG.run_turn(c, prompt2, 65, "w3_p0", do_shots=True)
    res["turn2"] = t2
    print("T2", json.dumps({k:t2[k] for k in ("local_echo_render_ms","first_assistant_visible_ms","saw_growth","reload_detected","sample_count","elapsed_s","shots")}, ensure_ascii=False))
    print("T2_end", json.dumps(t2["end_state"], ensure_ascii=False))

res["kernel_ok_after"] = kernel_ok()
with open(os.path.join(OUT, "_attempt2.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
c.close()
