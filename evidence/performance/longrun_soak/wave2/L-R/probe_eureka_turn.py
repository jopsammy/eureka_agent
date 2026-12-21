# -*- coding: utf-8 -*-
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drive  # noqa: E402

ADD = r"""() => {
  const btn = [...document.querySelectorAll('button')].find(b=>(b.innerText||'').trim()==='添加会话');
  if(!btn) return {ok:false, reason:'no add-session button'};
  btn.click();
  return {ok:true};
}"""

ST = r"""() => {
  const body = document.body ? document.body.innerText : '';
  return {
    hash: location.hash,
    nodes: document.getElementsByTagName('*').length,
    bodyLen: body.length,
    msgLike: document.querySelectorAll('[class*=message],[class*=Message],[class*=bubble],[class*=Bubble]').length,
    hasAck: body.includes('SOAK-ACK'),
    sessionAdd: [...document.querySelectorAll('button')].filter(b=>(b.innerText||'').trim()==='添加会话').length,
    tail: body.slice(-350),
  };
}"""


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    print("add", drive.ev("(" + ADD + ")()"))
    time.sleep(2.0)
    print("after-add", json.dumps(drive.ev("(" + ST + ")()"), ensure_ascii=False))
    print("set", drive.set_input("eureka soak turn 1 please acknowledge"))
    time.sleep(0.4)
    print("send", drive.click_send())
    for i in range(25):
        time.sleep(1.0)
        st = drive.ev("(" + ST + ")()")
        print(i, "nodes", st.get("nodes"), "msgLike", st.get("msgLike"),
              "ack", st.get("hasAck"), "bodyLen", st.get("bodyLen"))
        if st.get("hasAck"):
            break
    print("tail", (drive.ev("(" + ST + ")()") or {}).get("tail", ""))


if __name__ == "__main__":
    main()
