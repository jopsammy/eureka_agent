import sys, os, json, datetime
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cdp import CDP
import _run_gui as RG

OUT = os.path.dirname(os.path.abspath(__file__))
c = CDP().connect(); c.send("Runtime.enable"); c.send("Page.enable")
pre = json.loads(c.evaluate(r"""(() => {
  const sw=document.querySelector('[role=switch]');
  return JSON.stringify({ready:document.readyState,to:performance.timeOrigin,href:location.href,
    eurekaSwitch:sw?sw.getAttribute('aria-checked'):null,
    textarea:!!document.querySelector('textarea'),
    root:!!(document.querySelector('#messages')||document.querySelector('#agent-messages-scroll')),
    user:document.querySelectorAll('.message.message-user').length,
    asst:document.querySelectorAll('.message.message-assistant').length});
})()"""))
print("pre", json.dumps(pre, ensure_ascii=False))
t1 = RG.run_turn(c, "请用中文分点解释：为什么长程实践的 agent 需要独立的治理层，而不是把治理写进提示词？给出三点理由，每点两三句话，最后一句总结。", 75, "w3_t1", do_shots=True)
print(json.dumps({k:t1[k] for k in ("tag","set_textarea","local_echo_render_ms","first_assistant_visible_ms","saw_growth","reload_detected","sample_count","elapsed_s","shots")}, ensure_ascii=False, indent=1))
print("end_state", json.dumps(t1["end_state"], ensure_ascii=False, indent=1))
# save partial
with open(os.path.join(OUT, "_turn1_partial.json"), "w", encoding="utf-8") as f:
    json.dump({"pre":pre,"turn1":t1,"collected_at":datetime.datetime.now().isoformat(timespec="seconds")}, f, ensure_ascii=False, indent=1)
c.close()
