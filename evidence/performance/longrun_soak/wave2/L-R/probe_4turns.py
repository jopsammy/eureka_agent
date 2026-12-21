# -*- coding: utf-8 -*-
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drive  # noqa: E402

ST = r"""() => {
  const body = document.body ? document.body.innerText : '';
  const tas=[...document.querySelectorAll('textarea')].filter(x=>{const r=x.getBoundingClientRect();return r.width>50&&r.height>10;});
  return {acks:(body.match(/SOAK-ACK/g)||[]).length, bodyLen:body.length,
          nodes:document.getElementsByTagName('*').length,
          visTextareas:tas.length, firstVal: tas[0]?tas[0].value:'',
          tail: body.slice(-260)};
}"""


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    b = drive.ev("(" + r"""() => { const b=[...document.querySelectorAll('button')].find(x=>(x.innerText||'').trim()==='添加会话'); if(b){b.click();return true;} return false; }""" + ")()")
    print("add", b)
    time.sleep(2)
    for i in range(1, 5):
        txt = "DEBUGTURN %d marker-xyz" % i
        s0 = drive.ev("(" + ST + ")()")
        print("pre %d acks=%s firstVal=%r visTA=%s hasText=%s" % (i, s0['acks'], s0['firstVal'], s0['visTextareas'], txt in s0['tail'] or txt in (drive.ev("document.body.innerText") or '')))
        print("  set", drive.set_input(txt))
        time.sleep(0.3)
        print("  send", drive.click_send())
        for k in range(12):
            time.sleep(1.0)
            s = drive.ev("(" + ST + ")()")
            if s['acks'] > s0['acks']:
                break
        s = drive.ev("(" + ST + ")()")
        full = drive.ev("document.body.innerText") or ""
        print("post %d acks=%s nodes=%s userShown=%s ackShown=%s dt~%ds" % (
            i, s['acks'], s['nodes'], txt in full, ('SOAK-ACK' in full), k + 1))
        print("  tail:", s['tail'][-180:].replace("\n", " | "))


if __name__ == "__main__":
    main()
