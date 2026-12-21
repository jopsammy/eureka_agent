# -*- coding: utf-8 -*-
"""Drive helpers for L-R2 renderer (CDP 9675 / vite 5515)."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp  # noqa: E402

PORT = 9676
MATCH = "5516"


def ev(expr, timeout=8.0, await_promise=False):
    return cdp.evaluate(expr, port=PORT, match=MATCH, timeout=timeout, await_promise=await_promise)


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
    ev("document.querySelector('textarea') && document.querySelector('textarea').focus()")
    r1 = cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter",
                                             "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13}, port=PORT, match=MATCH)
    r2 = cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter",
                                             "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13}, port=PORT, match=MATCH)
    return {"down": r1.get("_error"), "up": r2.get("_error")}


def page_metrics():
    expr = "(" + r"""() => ({
      timeOrigin: performance.timeOrigin,
      now: performance.now(),
      nodes: document.getElementsByTagName('*').length,
      bodyLen: document.body ? document.body.innerText.length : -1,
      msgLike: document.querySelectorAll('[class*=message],[class*=Message],[class*=bubble],[class*=Bubble]').length,
      msgData: document.querySelectorAll('[data-message-id],[data-msg-id],[data-testid*=message]').length,
      cluster: document.querySelectorAll('[data-cluster-panel],[data-cluster-tree-panel],[data-cluster-panel-root]').length,
      clusterOpen: !!document.querySelector('[data-cluster-tree-open=true]'),
      clusterNodes: (()=>{const e=document.querySelector('[data-cluster-panel-root]');return e?Number(e.getAttribute('data-cluster-node-count')||0):null;})(),
      clusterDelegates: (()=>{const e=document.querySelector('[data-cluster-delegates]');return e?Number(e.getAttribute('data-cluster-delegates')||0):null;})(),
      blackbox: document.querySelectorAll('[data-blackbox]').length,
      govern: document.querySelectorAll('[data-cluster-governance],[class*=Geass],[class*=Homura],[class*=GN-004]').length,
      ideTree: document.querySelectorAll('[role=treeitem],.monaco-list-row').length,
      monaco: document.querySelectorAll('.monaco-editor').length,
      xterm: document.querySelectorAll('.xterm').length,
      textareas: document.querySelectorAll('textarea').length,
      buttons: document.querySelectorAll('button').length,
      acks: ((document.body?document.body.innerText:'') .match(/SOAK-ACK/g)||[]).length,
      convErr: (document.body?document.body.innerText:'').includes('TurnConvergenceError') || (document.body?document.body.innerText:'').includes('回合中断'),
      memory: performance.memory ? {
        used: performance.memory.usedJSHeapSize,
        total: performance.memory.totalJSHeapSize,
        limit: performance.memory.jsHeapSizeLimit,
      } : null,
      hash: location.hash,
      href: location.href,
      title: document.title,
    })""" + ")()"
    return ev(expr)


def reload():
    return cdp.call("Page.reload", {"ignoreCache": False}, port=PORT, match=MATCH, timeout=10)


def body_text():
    return ev("document.body ? document.body.innerText : ''", timeout=10)


def onclick_texts():
    """List visible clickable button/link labels for panel discovery."""
    expr = r"""() => {
      const out=[];
      for(const el of document.querySelectorAll('button,a,[role=tab],[role=button],[class*=tab]')){
        const r=el.getBoundingClientRect(); if(r.width<2||r.height<2) continue;
        const t=(el.innerText||el.getAttribute('aria-label')||'').trim();
        if(t) out.push(t.slice(0,24));
      }
      return out.slice(0,120);
    }"""
    return ev("(" + expr + ")()")


def click_text_contains(needle):
    expr = r"""(function(n){
      const els=[...document.querySelectorAll('button,a,[role=tab],[role=button],[class*=tab],[class*=Tab]')];
      for(const el of els){
        const r=el.getBoundingClientRect(); if(r.width<2||r.height<2) continue;
        const t=(el.innerText||el.getAttribute('aria-label')||'').trim();
        if(t.includes(n)){ el.click(); return {ok:true, label:t.slice(0,40)}; }
      }
      return {ok:false, needle:n};
    })(%s)""" % json.dumps(needle)
    return ev(expr)


def session_rows():
    expr = r"""() => {
      const rows=[...document.querySelectorAll('[class*=session],[class*=Session],[data-testid*=session]')]
        .filter(e=>{const r=e.getBoundingClientRect();return r.width>30&&r.height>10;});
      return rows.slice(0,40).map(e=>({t:(e.innerText||'').trim().slice(0,60),
        cls:(e.className&&e.className.toString().slice(0,60))||''}));
    }"""
    return ev("(" + expr + ")()")
