"""
f27.redesign / v10-converged machine preflight.
Only reads the sample and writes evidence under v10-converged/evidence/.
Run: python evidence/preflight_runner.py
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = Path(r"D:\eureka_agent\test_reports\f27\redesign\v10-converged")
HTML = BASE / "index.html"
EVID = BASE / "evidence"
SHOTS = EVID / "shots"
EVID.mkdir(parents=True, exist_ok=True)
SHOTS.mkdir(parents=True, exist_ok=True)

VIEWPORTS = [(1600, 980), (1100, 760)]
SCENES = ["current", "archive", "idle", "large", "fullscreen"]

JS_METRICS = r"""
() => {
  const q = (s, r=document) => [...r.querySelectorAll(s)];
  const nodes = q('[data-node]');
  const states = {}, buckets = {};
  for (const n of nodes) {
    states[n.dataset.state] = (states[n.dataset.state] || 0) + 1;
    buckets[n.dataset.bucket] = (buckets[n.dataset.bucket] || 0) + 1;
  }
  const rect = (el) => { const r = el.getBoundingClientRect(); return {l:r.left,t:r.top,r:r.right,b:r.bottom,w:r.width,h:r.height}; };
  const overlaps = (a,b,pad=0) => !(a.r+pad<=b.l || b.r+pad<=a.l || a.b+pad<=b.t || b.b+pad<=a.t);
  const labels = q('[data-label]');
  const labelRects = labels.map(rect);
  const nodeRects = nodes.map(n => rect(n.querySelector('.cube-body') || n));
  let labelOverlaps = 0, labelNodeOverlaps = 0, outOfStage = 0;
  for (let i=0;i<labelRects.length;i++) for (let j=i+1;j<labelRects.length;j++) if (overlaps(labelRects[i],labelRects[j],0)) labelOverlaps++;
  for (const a of labelRects) for (const n of nodeRects) if (overlaps(a,n,0)) labelNodeOverlaps++;
  for (const a of labelRects) if (a.l<10 || a.t<74 || a.r>innerWidth-10 || a.b>innerHeight-82) outOfStage++;
  const cam = {k:+document.body.dataset.camK||1, tx:+document.body.dataset.camTx||0, ty:+document.body.dataset.camTy||0};
  const flowEdges = q('[data-flow="1"]');
  const speed = [];
  for (const e of flowEdges) {
    const dots = [...e.parentElement.querySelectorAll('circle[data-flow-dot]')].filter(c=>{
      const mp = c.querySelector('mpath'); return mp && mp.getAttribute('href') === '#' + e.id;
    });
    if (!dots.length) continue;
    const am = dots[0].querySelector('animateMotion');
    const dur = parseFloat(am.getAttribute('dur')) || 0;
    let len = 0; try { len = e.getTotalLength() * cam.k; } catch(err) {}
    if (dur > 0 && len > 0) speed.push({pxPerSec: Math.round(len/dur*10)/10, dur, screenLen: Math.round(len)});
  }
  const flowDirectionOk = flowEdges.every(e => {
    const to = document.querySelector(`[data-node="${e.dataset.edgeTo}"]`);
    return to && to.dataset.parent === e.dataset.edgeFrom;
  });
  const smil = q('#camWorld animate, #camWorld animateMotion').length;
  const runningNodes = q('[data-node][data-bucket="running"]');
  const completedNodes = q('[data-node][data-bucket="completed"]');
  const thumb = document.querySelector('[data-thumb]');
  const thumbData = thumb ? {
    present:true, tier:thumb.dataset.thumbTier,
    internalNodes:q('[data-node]',thumb).length, labels:q('[data-label]',thumb).length,
    readonly:thumb.dataset.readonly==='true', omitted:+thumb.dataset.thumbOmitted||0
  } : {present:false,tier:null,internalNodes:0,labels:0,readonly:true,omitted:0};
  const finite = document.getAnimations ? document.getAnimations().filter(a=>{try{return a.effect&&a.effect.getTiming().iterations===Infinity}catch(e){return false}}).length : 0;
  const noPlate = labels.every(l=>{const cs=getComputedStyle(l);return cs.backgroundColor==='rgba(0, 0, 0, 0)' && cs.borderTopWidth==='0px';});
  return {
    scene: document.body.dataset.scene, fs: document.body.dataset.fs==='true',
    node: {
      count:nodes.length, states, buckets,
      rectCount:q('[data-node] rect').length,
      statusIcons:q('[data-node] [data-status-icon]').length,
      grammar:document.body.dataset.stateGrammar,
      runningSweep:runningNodes.filter(n=>n.querySelector('[data-highlight-sweep]')).length,
      runningArc:runningNodes.filter(n=>n.querySelector('[data-orbit-arc]')).length,
      completedSweep:completedNodes.filter(n=>n.querySelector('[data-highlight-sweep]')).length,
      completedArc:completedNodes.filter(n=>n.querySelector('[data-orbit-arc]')).length,
      unknownDashed:q('[data-node][data-state="unknown"][data-edge-style="dashed"]').length,
      requestedDashed:q('[data-node][data-state="requested"][data-edge-style="dashed"]').length,
      rough:q('[data-node] .mat-rough').length,
      aged:q('[data-node] .mat-aged').length,
      frost:q('[data-node] .mat-frost').length,
      g3:q('[data-node][data-geom="G3"]').length
    },
    label: {
      count:labels.length, budget:+document.body.dataset.labelBudget||0,
      forced:+document.body.dataset.labelForced||0, pinned:q('[data-label-pinned="1"]').length,
      overflowHud:+document.body.dataset.labelOverflow||0,
      tiers:labels.reduce((a,l)=>{a[l.dataset.labelTier]=(a[l.dataset.labelTier]||0)+1;return a;},{}),
      labelOverlaps, labelNodeOverlaps, outOfStage,
      noPlate, pointerEvents:getComputedStyle(document.querySelector('#labelLayer')).pointerEvents,
      leaderMax:+document.body.dataset.leaderMax||0
    },
    flow: {
      edges:flowEdges.length, dots:q('[data-flow-dot]').length, totalEdges:q('.edge').length,
      speeds:speed, minPxPerSec:speed.length?Math.min(...speed.map(x=>x.pxPerSec)):null,
      maxPxPerSec:speed.length?Math.max(...speed.map(x=>x.pxPerSec)):null,
      directionOk:flowDirectionOk, smil
    },
    bg: {
      particles:q('[data-bg-particle]').length, state:document.body.dataset.bg,
      motionParticles:+document.body.dataset.motionParticles||0
    },
    counts: {statusButtons:q('[data-status-count]').length},
    forbidden: {
      legendItems:q('[data-legend-item]').length, legendBox:q('#legendItems').length,
      tray:q('[data-role="state-tray"]').length, trayTrigger:q('[data-role="state-tray-trigger"]').length,
      mirror:q('[data-state-mirror]').length, cubeGlyph:q('.cube-glyph').length,
      themeButtons:q('[data-theme-btn]').length, detailButtons:q('[data-detail]').length
    },
    overflow: {
      scrollW:document.documentElement.scrollWidth, innerW:innerWidth,
      scrollH:document.documentElement.scrollHeight, innerH:innerHeight,
      docOverflow:document.documentElement.scrollWidth!==innerWidth || document.documentElement.scrollHeight!==innerHeight
    },
    motion: {infinite:finite, active:document.body.dataset.motionActive==='1'},
    cam,
    thumb:thumbData,
    gov: {dockFields:q('[data-gov-field]').length, families:q('[data-gov-family]').length,
          members:q('[data-gov-member]').length, canvasGovNodes:q('[data-gov-node]').length},
    env: {
      theme:document.body.dataset.theme, themeColor:getComputedStyle(document.body).backgroundColor,
      stageColor:getComputedStyle(document.querySelector('.stage-bg')).backgroundImage.slice(0,120),
      reduced:matchMedia('(prefers-reduced-motion: reduce)').matches,
      url:location.href, timeOrigin:performance.timeOrigin
    }
  };
}
"""

JS_LABEL_ERR = r"""
() => {
  const cam={k:+document.body.dataset.camK, tx:+document.body.dataset.camTx, ty:+document.body.dataset.camTy};
  const out=[];
  document.querySelectorAll('[data-label]').forEach(l=>{
    const n=document.querySelector(`[data-node="${l.dataset.labelFor}"]`);
    if(!n) return;
    const m=(n.getAttribute('transform')||'').match(/translate\(([-\d.]+)\s+([-\d.]+)\)/);
    if(!m) return;
    const ax=+m[1]*cam.k+cam.tx, ay=+m[2]*cam.k+cam.ty;
    const ex=ax+(+l.dataset.followDx||0), ey=ay+(+l.dataset.followDy||0);
    const r=l.getBoundingClientRect();
    out.push({id:l.dataset.labelFor, pinned:l.dataset.labelPinned==='1', dx:Math.abs(r.left-ex), dy:Math.abs(r.top-ey)});
  });
  const errs=out.map(x=>x.dx+x.dy);
  return {labels:out.length, maxError:errs.length?Math.max(...errs):null,
          pinned:out.filter(x=>x.pinned).length, errors:out};
}
"""


def new_page(browser, w, h, reduced=False):
    ctx = browser.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference")
    page = ctx.new_page()
    errors = {"console": [], "pageerror": [], "external": []}
    page.on("console", lambda m: errors["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors["pageerror"].append(str(e)))
    page.on("request", lambda r: errors["external"].append(r.url) if not (r.url.startswith("file:") or r.url.startswith("data:")) else None)
    page.goto(HTML.as_uri())
    page.wait_for_timeout(450)
    return ctx, page, errors


def run_metrics(page):
    return page.evaluate(JS_METRICS)


def evaluate_verdict(run):
    issues = []
    if run["errors"]["console"] or run["errors"]["pageerror"] or run["errors"]["external"]:
        issues.append("errors")
    if run["overflow"]["docOverflow"]:
        issues.append("overflow")
    n = run["node"]
    if n["count"] == 0:
        issues.append("no-nodes")
    if n["rectCount"]:
        issues.append("rect-in-node")
    if n["statusIcons"]:
        issues.append("status-icon")
    if n["grammar"] != "material":
        issues.append("grammar")
    if run["label"]["count"] > run["label"]["budget"]:
        issues.append("label-over-budget")
    if run["label"]["budget"] > 24:
        issues.append("budget-over-24")
    if run["label"]["labelOverlaps"] or run["label"]["labelNodeOverlaps"] or run["label"]["outOfStage"]:
        issues.append("label-collision")
    if not run["label"]["noPlate"]:
        issues.append("label-plate")
    if run["scene"] in ("current", "large") and not run["fs"] and run["label"]["count"] != 0:
        issues.append("panel-labels")
    if run["fs"] and run["label"]["count"] == 0:
        issues.append("fullscreen-no-labels")
    if run["scene"] == "large" and not run["fs"] and run["label"]["count"] == 0:
        pass
    if run["scene"] == "current":
        if run["flow"]["edges"] < 8:
            issues.append("flow-under-8")
        if run["flow"]["edges"] > 24:
            issues.append("flow-over-24")
        if run["flow"]["edges"] >= run["flow"]["totalEdges"]:
            issues.append("all-edges-flow")
        if n["runningSweep"] == 0 or n["runningArc"] == 0:
            issues.append("running-motion-missing")
        if n["completedSweep"] or n["completedArc"]:
            issues.append("completed-loop")
        if n["unknownDashed"] == 0:
            issues.append("unknown-dashed-missing")
        if run["bg"]["particles"] == 0:
            issues.append("bg-missing")
    if run["scene"] == "idle":
        if run["motion"]["infinite"] != 0:
            issues.append("idle-motion")
        if run["bg"]["particles"] != 0:
            issues.append("idle-bg")
        if run["flow"]["edges"] != 0:
            issues.append("idle-flow")
        if n["runningSweep"] or n["runningArc"]:
            issues.append("idle-running")
    if run["scene"] == "archive":
        if not run["thumb"]["present"]:
            issues.append("archive-no-thumb")
        if run["thumb"]["internalNodes"] or run["thumb"]["labels"]:
            issues.append("thumb-not-isolated")
        if run["motion"]["infinite"] != 0:
            issues.append("archive-motion")
    if run["forbidden"]["tray"] or run["forbidden"]["mirror"] or run["forbidden"]["legendItems"]:
        issues.append("forbidden-legend")
    if run["forbidden"]["themeButtons"]:
        issues.append("theme-switch")
    return "PASS" if not issues else "FAIL", issues


def main():
    out = {
        "sample": "v10-converged",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "viewports": VIEWPORTS,
        "runs": [], "flows": {}, "redGreen": [], "summary": {}
    }
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        for w, h in VIEWPORTS:
            ctx, page, errors = new_page(browser, w, h)
            for scene in SCENES:
                page.click(f'[data-scene-btn="{scene}"]')
                if scene == "fullscreen":
                    page.wait_for_timeout(950)
                else:
                    page.wait_for_timeout(550)
                m = run_metrics(page)
                run = {**m, "run_id": f"V10:{scene}:{w}x{h}", "scene": scene, "vp": [w, h], "errors": errors}
                verdict, issues = evaluate_verdict(run)
                run["verdict"] = verdict
                run["issues"] = issues
                out["runs"].append(run)
                # screenshots: keep only key ones
                key = f"{scene}_{w}x{h}.png"
                if scene in ("current", "archive", "idle", "fullscreen") or (scene == "large" and w == 1100):
                    page.screenshot(path=str(SHOTS / key))
            ctx.close()

        # ── flow 1: focus + card + input/output + filter ──────────────
        ctx, page, errors = new_page(browser, 1600, 980)
        page.click('[data-node="A_187"]', force=True)
        page.wait_for_timeout(60)
        early = page.evaluate("""() => {
          const n=document.querySelector('[data-node="A_187"]');
          return {selected:n.dataset.selected, cardOpen:!document.querySelector('[data-node-card]').hidden,
                  focusButton:!!document.querySelector('#nodeCard [data-focus], #nodeCard [data-focus-btn]')};
        }""")
        page.wait_for_timeout(260)
        rise = page.evaluate("""() => {
          const el=document.querySelector('[data-node="A_187"] .cube-lift');
          return {transform:getComputedStyle(el).transform, selected:document.querySelector('[data-node="A_187"]').dataset.selected};
        }""")
        page.wait_for_timeout(300)
        card = page.evaluate("""() => {
          const card=document.querySelector('#nodeCard');
          const panels=[...card.querySelectorAll('[data-panel]')];
          return {
            open: !card.hidden,
            text: card.innerText,
            panels: panels.map(d=>({p:d.dataset.panel, open:d.open, kind:d.dataset.outputKind})),
            hasForbidden: /父线程|扩补|证据|签名/.test(card.innerText),
            focusButtons: [...card.querySelectorAll('button')].filter(b=>/聚焦/.test(b.textContent)).length
          };
        }""")
        page.click('[data-panel="input"] summary')
        page.wait_for_timeout(120)
        inputMd = page.evaluate("""() => {
          const d=document.querySelector('[data-panel="input"]');
          const md=d.querySelector('[data-panel-md]');
          return {open:d.open, h4:md.querySelectorAll('h4').length, li:md.querySelectorAll('li').length, text:md.innerText.slice(0,160)};
        }""")
        page.click('[data-panel="output"] summary')
        page.wait_for_timeout(120)
        outputMd = page.evaluate("""() => {
          const d=document.querySelector('[data-panel="output"]');
          const md=d.querySelector('[data-panel-md]');
          return {open:d.open, kind:d.dataset.outputKind, h4:md.querySelectorAll('h4').length, text:md.innerText.slice(0,160)};
        }""")
        page.screenshot(path=str(SHOTS / "flow_detail_panels.png"))
        page.click('[data-card-close]')
        page.click('[data-status-count="completed"]')
        page.wait_for_timeout(150)
        filterOn = page.evaluate("""() => ({pressed:document.querySelector('[data-status-count="completed"]').getAttribute('aria-pressed'), filtered:document.querySelectorAll('.node.filtered').length})""")
        page.click('[data-status-count="completed"]')
        page.wait_for_timeout(120)
        filterOff = page.evaluate("""() => ({pressed:document.querySelector('[data-status-count="completed"]').getAttribute('aria-pressed'), filtered:document.querySelectorAll('.node.filtered').length})""")
        out["flows"]["focusCardPanelsFilter"] = {
            "early": early, "rise": rise, "card": card, "input": inputMd, "output": outputMd,
            "filterOn": filterOn, "filterOff": filterOff, "errors": errors
        }
        ctx.close()

        # ── flow 2: label follow (drag + zoom, 3 samples each) ────────
        ctx, page, errors = new_page(browser, 1600, 980)
        page.click('[data-scene-btn="fullscreen"]')
        page.wait_for_timeout(1100)
        base = page.evaluate(JS_LABEL_ERR)
        drag = []
        page.mouse.move(800, 500)
        page.mouse.down()
        for dx, dy in [(60, -30), (120, -60), (200, -90)]:
            page.mouse.move(800 + dx, 500 + dy)
            page.wait_for_timeout(45)
            drag.append(page.evaluate(JS_LABEL_ERR))
        page.mouse.up()
        page.wait_for_timeout(350)
        zoom = []
        page.mouse.move(800, 500)
        for _ in range(3):
            page.mouse.wheel(0, -120)
            page.wait_for_timeout(80)
            zoom.append(page.evaluate(JS_LABEL_ERR))
        page.wait_for_timeout(300)
        budget = page.evaluate("""() => ({count:document.querySelectorAll('[data-label]').length, budget:+document.body.dataset.labelBudget, pinned:document.querySelectorAll('[data-label-pinned="1"]').length})""")
        page.screenshot(path=str(SHOTS / "flow_labels_follow.png"))
        out["flows"]["labelFollow"] = {
            "base": base, "drag": drag, "zoom": zoom, "final": budget,
            "maxError": max([x["maxError"] for x in [base] + drag + zoom if x["maxError"] is not None]),
            "samples": 6, "errors": errors
        }
        ctx.close()

        # ── flow 3: running output + terminated (reason) + receipt ────
        ctx, page, errors = new_page(browser, 1600, 980)
        page.click('[data-node="B1"]', force=True)
        page.wait_for_timeout(520)
        runningOut = page.evaluate("""() => {
          const d=document.querySelector('[data-panel="output"]');
          d.open=true;
          return {kind:d.dataset.outputKind, text:d.querySelector('[data-panel-md]').innerText};
        }""")
        page.click('[data-card-close]')
        page.click('[data-node="C2"]', force=True)
        page.wait_for_timeout(520)
        termOut = page.evaluate("""() => {
          const d=document.querySelector('[data-panel="output"]');
          d.open=true;
          return {kind:d.dataset.outputKind, text:d.querySelector('[data-panel-md]').innerText};
        }""")
        page.click('[data-card-close]')
        page.click('[data-node="C_187"]', force=True)
        page.wait_for_timeout(480)
        page.click('[data-terminate]')
        page.wait_for_timeout(120)
        reasons = page.evaluate("""() => [...document.querySelectorAll('[data-term-reason]')].map(x=>x.dataset.termReason)""")
        page.click('[data-term-reason="direction_drift"]')
        page.click('#termConfirm')
        page.wait_for_timeout(750)
        receipt = page.evaluate("""() => ({
          open:!document.querySelector('#receiptDrawer').hidden,
          kinds:[...document.querySelectorAll('[data-receipt-kind]')].map(x=>x.dataset.receiptKind),
          delivery:[...document.querySelectorAll('[data-receipt-delivery]')].map(x=>x.dataset.receiptDelivery),
          userMessagesAdded:document.body.dataset.userMessagesAdded,
          parentInterrupted:document.body.dataset.parentInterrupted,
          promptCalls:document.body.dataset.promptCalls,
          parentUserMsgDiff:document.body.dataset.parentUserMsgDiff,
          termText:document.querySelector('[data-receipt-kind="task_terminated"]').innerText
        })""")
        page.screenshot(path=str(SHOTS / "flow_termination_receipt.png"))
        out["flows"]["runningTerminatedReceipt"] = {
            "runningOutput": runningOut, "preTerminatedOutput": termOut, "reasons": reasons,
            "receipt": receipt, "errors": errors
        }
        ctx.close()

        # ── flow 4: no-reason termination ─────────────────────────────
        ctx, page, errors = new_page(browser, 1600, 980)
        page.click('[data-node="C_187"]', force=True)
        page.wait_for_timeout(480)
        page.click('[data-terminate]')
        page.wait_for_timeout(120)
        page.click('[data-term-reason="none"]')
        page.click('#termConfirm')
        page.wait_for_timeout(750)
        receiptNo = page.evaluate("""() => ({
          kinds:[...document.querySelectorAll('[data-receipt-kind]')].map(x=>x.dataset.receiptKind),
          termText:document.querySelector('[data-receipt-kind="task_terminated"]').innerText,
          userMessagesAdded:document.body.dataset.userMessagesAdded,
          parentInterrupted:document.body.dataset.parentInterrupted,
          promptCalls:document.body.dataset.promptCalls
        })""")
        page.click('[data-close-drawer]')
        page.wait_for_timeout(250)
        page.click('[data-node="C_187"]', force=True)
        page.wait_for_timeout(520)
        noReasonOut = page.evaluate("""() => {
          const d=document.querySelector('[data-panel="output"]');
          d.open=true;
          return {kind:d.dataset.outputKind, text:d.querySelector('[data-panel-md]').innerText,
                  preview:d.querySelector('[data-panel-preview]').innerText};
        }""")
        out["flows"]["noReasonTermination"] = {"receipt": receiptNo, "output": noReasonOut, "errors": errors}
        ctx.close()

        # ── flow 5: archive thumbnails + gov dock ─────────────────────
        ctx, page, errors = new_page(browser, 1600, 980)
        gov = page.evaluate("""() => ({fields:document.querySelectorAll('[data-gov-field]').length, families:document.querySelectorAll('[data-gov-family]').length, members:document.querySelectorAll('[data-gov-member]').length, canvasGovNodes:document.querySelectorAll('[data-gov-node]').length})""")
        page.click('[data-scene-btn="archive"]')
        page.wait_for_timeout(500)
        m0 = page.evaluate("""() => ({tiers:[...document.querySelectorAll('[data-thumb-tier]')].map(x=>x.dataset.thumbTier), nodes:document.querySelectorAll('[data-thumb] [data-node]').length, labels:document.querySelectorAll('[data-thumb] [data-label]').length})""")
        page.click('[data-toggle-row="186"]')
        page.wait_for_timeout(300)
        m1 = page.evaluate("""() => ({tiers:[...document.querySelectorAll('[data-thumb-tier]')].map(x=>x.dataset.thumbTier), nodes:document.querySelectorAll('[data-thumb] [data-node]').length, labels:document.querySelectorAll('[data-thumb] [data-label]').length})""")
        page.click('[data-open-m2="186"]')
        page.wait_for_timeout(300)
        m2 = page.evaluate("""() => ({tiers:[...document.querySelectorAll('#m2Thumb [data-thumb-tier]')].map(x=>x.dataset.thumbTier), nodes:document.querySelectorAll('#m2Thumb [data-node]').length, labels:document.querySelectorAll('#m2Thumb [data-label]').length, anomalies:document.querySelectorAll('[data-anomaly-index]').length})""")
        page.screenshot(path=str(SHOTS / "flow_archive_m2.png"))
        out["flows"]["govArchive"] = {"gov": gov, "m0": m0, "m1": m1, "m2": m2, "errors": errors}
        ctx.close()

        # ── flow 6: reduced motion ────────────────────────────────────
        ctx, page, errors = new_page(browser, 1600, 980, reduced=True)
        reduced = run_metrics(page)
        reduced_fs = None
        page.click('[data-scene-btn="fullscreen"]')
        page.wait_for_timeout(900)
        reduced_fs = run_metrics(page)
        out["flows"]["reducedMotion"] = {"panel": reduced, "fullscreen": reduced_fs, "errors": errors}
        ctx.close()

        browser.close()

    runs = out["runs"]
    out["summary"] = {
        "runs_total": len(runs),
        "pass": sum(1 for r in runs if r["verdict"] == "PASS"),
        "fail": sum(1 for r in runs if r["verdict"] == "FAIL"),
        "playable": all(r["verdict"] == "PASS" for r in runs),
        "fullscreen": {r["vp"][0]: {"labels": r["label"]["count"], "budget": r["label"]["budget"], "pinned": r["label"]["pinned"]}
                       for r in runs if r["fs"]},
        "flow_current": next(({"edges": r["flow"]["edges"], "dots": r["flow"]["dots"], "totalEdges": r["flow"]["totalEdges"],
                               "minPxPerSec": r["flow"]["minPxPerSec"], "maxPxPerSec": r["flow"]["maxPxPerSec"]}
                              for r in runs if r["scene"] == "current" and r["vp"][0] == 1600), None),
        "label_follow_max_error_px": out["flows"]["labelFollow"]["maxError"],
    }

    # RED/GREEN assertions (counterfactual must be false, positive must be true)
    red = []
    def add(name, green, detail):
        red.append({"assertion": name, "green": bool(green), "detail": detail})

    cur = next(r for r in runs if r["scene"] == "current" and r["vp"][0] == 1600)
    add("node inner <rect> == 0", cur["node"]["rectCount"] == 0, cur["node"]["rectCount"])
    add("state icons == 0", cur["node"]["statusIcons"] == 0, cur["node"]["statusIcons"])
    add("completed has no loop highlight/arc", cur["node"]["completedSweep"] == 0 and cur["node"]["completedArc"] == 0,
        [cur["node"]["completedSweep"], cur["node"]["completedArc"]])
    add("running has sweep + arc", cur["node"]["runningSweep"] > 0 and cur["node"]["runningArc"] > 0,
        [cur["node"]["runningSweep"], cur["node"]["runningArc"]])
    add("flow edges >= 8 and not all edges", 8 <= cur["flow"]["edges"] < cur["flow"]["totalEdges"],
        [cur["flow"]["edges"], cur["flow"]["totalEdges"]])
    add("flow direction parent -> child", cur["flow"]["directionOk"], cur["flow"]["directionOk"])
    add("fullscreen labels 1600 near-only 18-24 / budget 24", 18 <= out["summary"]["fullscreen"][1600]["labels"] <= 24,
        out["summary"]["fullscreen"][1600])
    add("label follow <= 2px", out["flows"]["labelFollow"]["maxError"] <= 2, out["flows"]["labelFollow"]["maxError"])
    add("input/output panels always present", len(out["flows"]["focusCardPanelsFilter"]["card"]["panels"]) == 2,
        out["flows"]["focusCardPanelsFilter"]["card"]["panels"])
    add("no parent-thread/evidence/signature in card", not out["flows"]["focusCardPanelsFilter"]["card"]["hasForbidden"],
        out["flows"]["focusCardPanelsFilter"]["card"]["hasForbidden"])
    add("running output is 工作中", "工作中" in out["flows"]["runningTerminatedReceipt"]["runningOutput"]["text"],
        out["flows"]["runningTerminatedReceipt"]["runningOutput"])
    add("terminated output carries human reason", "方向不对了" in out["flows"]["runningTerminatedReceipt"]["preTerminatedOutput"]["text"],
        out["flows"]["runningTerminatedReceipt"]["preTerminatedOutput"])
    add("no-reason output says 人类终止（无理由）", "人类终止（无理由）" in out["flows"]["noReasonTermination"]["output"]["text"],
        out["flows"]["noReasonTermination"]["output"]["preview"])
    add("receipt A/B completed + C terminated", out["flows"]["runningTerminatedReceipt"]["receipt"]["kinds"] == ["task_result","task_result","task_terminated"],
        out["flows"]["runningTerminatedReceipt"]["receipt"]["kinds"])
    add("receipt zero parent side effects",
        out["flows"]["runningTerminatedReceipt"]["receipt"]["userMessagesAdded"] == "0"
        and out["flows"]["runningTerminatedReceipt"]["receipt"]["parentInterrupted"] == "false"
        and out["flows"]["runningTerminatedReceipt"]["receipt"]["promptCalls"] == "0",
        {k: out["flows"]["runningTerminatedReceipt"]["receipt"][k] for k in ("userMessagesAdded","parentInterrupted","promptCalls")})
    add("no legend / tray / mirror", cur["forbidden"]["legendItems"] == 0 and cur["forbidden"]["tray"] == 0 and cur["forbidden"]["mirror"] == 0,
        cur["forbidden"])
    add("no theme switch", cur["forbidden"]["themeButtons"] == 0, cur["forbidden"]["themeButtons"])
    add("sand only", cur["env"]["theme"] == "sand" and "243" in cur["env"]["themeColor"], [cur["env"]["theme"], cur["env"]["themeColor"]])
    add("idle fully static", next(r for r in runs if r["scene"] == "idle")["motion"]["infinite"] == 0,
        next(r for r in runs if r["scene"] == "idle")["motion"]["infinite"])
    add("reduced motion zero loop/particles/smil",
        out["flows"]["reducedMotion"]["panel"]["motion"]["infinite"] == 0
        and out["flows"]["reducedMotion"]["panel"]["bg"]["particles"] == 0
        and out["flows"]["reducedMotion"]["fullscreen"]["motion"]["infinite"] == 0
        and out["flows"]["reducedMotion"]["panel"]["flow"]["smil"] == 0
        and out["flows"]["reducedMotion"]["fullscreen"]["flow"]["smil"] == 0,
        {"panel": out["flows"]["reducedMotion"]["panel"]["motion"]["infinite"],
         "bg": out["flows"]["reducedMotion"]["panel"]["bg"]["particles"],
         "fs": out["flows"]["reducedMotion"]["fullscreen"]["motion"]["infinite"],
         "smil": out["flows"]["reducedMotion"]["panel"]["flow"]["smil"]})
    add("no doc overflow 1600/1100", all(not r["overflow"]["docOverflow"] for r in runs),
        [r["overflow"]["docOverflow"] for r in runs if r["overflow"]["docOverflow"]])
    add("no console/pageerror/external", all(not (r["errors"]["console"] or r["errors"]["pageerror"] or r["errors"]["external"]) for r in runs),
        [r["run_id"] for r in runs if r["errors"]["console"] or r["errors"]["pageerror"] or r["errors"]["external"]])
    out["redGreen"] = red
    out["summary"]["redGreenGreen"] = sum(1 for x in red if x["green"])
    out["summary"]["redGreenTotal"] = len(red)

    (EVID / "preflight.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out["summary"], ensure_ascii=False, indent=2))
    for r in runs:
        if r["verdict"] != "PASS":
            print("FAIL", r["run_id"], r["issues"])
    for x in red:
        if not x["green"]:
            print("RED", x["assertion"], x["detail"])


if __name__ == "__main__":
    main()
