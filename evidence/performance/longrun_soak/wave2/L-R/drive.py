# -*- coding: utf-8 -*-
"""Drive helpers for L-R renderer (CDP)."""
import os
import sys
import time
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp  # noqa: E402

PORT = 9673


def ev(expr, timeout=8.0, await_promise=False):
    return cdp.evaluate(expr, port=PORT, timeout=timeout, await_promise=await_promise)


def set_input(text):
    expr = r"""(function(t){
      let ta = [...document.querySelectorAll('textarea')].find(x=>{
        const r=x.getBoundingClientRect(); return r.width>50 && r.height>10;
      });
      if(!ta) return {ok:false, reason:'no textarea'};
      ta.focus();
      const proto = window.HTMLTextAreaElement.prototype;
      const setter = Object.getOwnPropertyDescriptor(proto,'value').set;
      setter.call(ta, t);
      ta.dispatchEvent(new Event('input',{bubbles:true}));
      ta.dispatchEvent(new Event('change',{bubbles:true}));
      return {ok:true, len: ta.value.length};
    })(%s)""" % json.dumps(text)
    return ev(expr)


def click_send():
    expr = r"""(function(){
      const icon = document.querySelector('.icon-ic_send');
      if(icon){
        const r=icon.getBoundingClientRect();
        icon.click();
        return {ok:true, via:'icon', rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]};
      }
      const btns = [...document.querySelectorAll('button')].filter(b=>{const r=b.getBoundingClientRect();return r.width>2&&r.height>2;});
      const cands = btns.filter(b=>{const r=b.getBoundingClientRect();return r.y>480 && r.x>800;});
      const btn = cands.sort((a,b)=>b.getBoundingClientRect().x-a.getBoundingClientRect().x)[0] || null;
      if(!btn) return {ok:false, reason:'no send button'};
      const r=btn.getBoundingClientRect(); btn.click();
      return {ok:true, via:'button', rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]};
    })()"""
    return ev(expr)


def press_enter():
    # focus textarea then dispatch Enter via CDP Input
    ev("document.querySelector('textarea') && document.querySelector('textarea').focus()")
    r1 = cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter",
                                             "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13}, port=PORT)
    r2 = cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter",
                                             "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13}, port=PORT)
    return {"down": r1.get("_error"), "up": r2.get("_error")}


MSG_STATE = r"""() => {
  const body = document.body ? document.body.innerText : '';
  const blocks = [...document.querySelectorAll('[class*=message],[class*=Message],[class*=bubble],[class*=Bubble]')];
  return {
    nodes: document.getElementsByTagName('*').length,
    bodyLen: body.length,
    msgLike: blocks.length,
    hasAck: body.includes('SOAK-ACK'),
    tail: body.slice(-500),
  };
}"""


def message_state():
    return ev("(" + MSG_STATE + ")()")


def node_count():
    return ev("document.getElementsByTagName('*').length")


def page_metrics():
    return ev("(" + r"""() => ({
      timeOrigin: performance.timeOrigin,
      now: performance.now(),
      nodes: document.getElementsByTagName('*').length,
      bodyLen: document.body ? document.body.innerText.length : -1,
      htmlLen: document.documentElement ? document.documentElement.outerHTML.length : -1,
      msgLike: document.querySelectorAll('[class*=message],[class*=Message],[class*=bubble],[class*=Bubble]').length,
      cluster: document.querySelectorAll('[class*=cluster],[class*=Cluster]').length,
      monaco: document.querySelectorAll('.monaco-editor').length,
      xterm: document.querySelectorAll('.xterm').length,
      memory: performance.memory ? {
        used: performance.memory.usedJSHeapSize,
        total: performance.memory.totalJSHeapSize,
        limit: performance.memory.jsHeapSizeLimit,
      } : null,
      hash: location.hash,
      href: location.href,
      title: document.title,
    })""" + ")()")


def reload():
    return cdp.call("Page.reload", {"ignoreCache": False}, port=PORT, timeout=10)
