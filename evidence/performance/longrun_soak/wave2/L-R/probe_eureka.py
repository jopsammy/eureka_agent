# -*- coding: utf-8 -*-
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drive  # noqa: E402


STATE = r"""() => {
  const sw = document.querySelector('[data-madoka-switch]');
  const body = document.body ? document.body.innerText : '';
  const dlgs = [...document.querySelectorAll('[role=dialog],[class*=modal],[class*=Modal]')]
    .filter(e=>{const r=e.getBoundingClientRect();return r.width>50&&r.height>20;})
    .map(e=>(e.innerText||'').trim().slice(0,200));
  return {
    state: sw ? sw.getAttribute('data-madoka-state') : null,
    phase: sw ? sw.getAttribute('data-madoka-phase') : null,
    degraded: sw ? sw.getAttribute('data-madoka-degraded') : null,
    hash: location.hash, title: document.title,
    dialogs: dlgs,
    bodyTail: body.slice(-400),
  };
}"""


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    print("START", json.dumps(drive.ev("(" + STATE + ")()"), ensure_ascii=False))
    # click the switch if chatbox
    r = drive.ev(r"""() => {
      const sw = document.querySelector('[data-madoka-switch]');
      if(!sw) return {ok:false, reason:'no switch'};
      const target = sw.querySelector('[role=switch]') || sw;
      target.click();
      return {ok:true, clicked: target.tagName};
    }""")
    print("CLICK", r)
    for i in range(30):
        time.sleep(1.0)
        st = drive.ev("(" + STATE + ")()")
        print(i, "state", st.get("state"), "phase", st.get("phase"),
              "hash", st.get("hash"), "dialogs", len(st.get("dialogs") or []))
        if st.get("state") == "eureka" and st.get("phase") in (None, "idle") and st.get("hash") not in (None, "", "#/"):
            break
    print("END", json.dumps(drive.ev("(" + STATE + ")()"), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
