// Electron render script for Eureka issue #55 infographic.
//
// Full-size mode (default):
//   electron.exe render.js [--out <png>] [--dsf 1|1.5] [--assert <json>]
//   canvas 2560x1600 CSS px; assertions written to render_assertions.json
//
// Preview mode (thumbnail, no layout assertions):
//   electron.exe render.js --preview 1200 [--out <png>] [--assert <json>]
//   renders the 2560x1600 canvas scaled by CSS transform into a 1200x750 window;
//   assertions written to render_assertions_preview.json, exit code always 0.
const { app, BrowserWindow } = require('electron');
const fs = require('fs');
const path = require('path');

const args = process.argv.slice(1);
function arg(name, def) {
  const eq = args.find((a) => a.startsWith('--' + name + '='));
  if (eq) return eq.slice(name.length + 3);
  const i = args.indexOf('--' + name);
  if (i >= 0 && i + 1 < args.length) return args[i + 1];
  return def;
}

const here = __dirname;
const htmlPath = path.join(here, 'issue55_projection_verdict_case.html');
const outPath = arg('out', path.join(here, 'issue55_projection_verdict_case.png'));
const previewW = arg('preview', '');
const isPreview = previewW !== '';
const assertPath = arg(
  'assert',
  path.join(here, isPreview ? 'render_assertions_preview.json' : 'render_assertions.json')
);
const dsf = Number(arg('dsf', '1')) || 1;

const CW = 2560;
const CH = 1600;
const W = isPreview ? Math.round(Number(previewW)) : CW;
const H = isPreview ? Math.round((CH * W) / CW) : CH;
const SCALE = W / CW;

// Elements whose own text is checked for truncation.
const TEXT_SEL = [
  '.kicker', 'h1', '.sub',
  '.ct', '.ct-en', '.cr',
  '.an', '.aen', '.ad', '.aden',
  '.mn', '.men', '.md', '.mden', '.lfoot',
  '.scn', '.sen', '.judge', '.jcn', '.jen',
  '.rtitle', '.rcpt', '.rh', '.rb', '.rbe',
  '.okrow', '.okt', '.oke', '.sl', '.dh', '.dl', '.fail3', '.f3cn', '.f3en', '.f3src', '.rc', '.rccn', '.rcen',
  '.chip', '.cn', '.cd', '.cde',
  '.bh', '.bm', '.be', '.footer'
].join(', ');

// Forbidden vocabulary (private names / internal jargon / the route-A label).
// Checked on BOTH the HTML source and the extracted visible text.
const FORBIDDEN = [
  'D_div', 'D_ack', 'D_self', 'D_end',
  'TurnConvergenceError', 'hadExecutionEvidence', 'kernelSessionId',
  'turnConvergenceSentinel', 'probeKernelSessionBusyFromBridge',
  'tryResumeOnSentinel', 'reconcileKernelTruth',
  'step-finish', 'time.completed', 'time.created',
  '/message', '/state', '/api/',
  'stale_busy_healed_total', 'lease renew_failures_total', 'lease_lost_total',
  'A-8', 'A-9', 'R12', 'R14A', 'F17', 'F702',
  'anya', 'fail-closed', 'popper', '五条件合取', '归因',
  '路线 A', '路线A', 'Route A', 'A 路线', '修法 A', '修法A', 'Fix A'
];

// Budget: visible characters (whitespace stripped, both CN and EN) must not
// exceed half of the previous edition (~3,621 chars incl. spaces / 3,069 sans
// spaces) — hard cap 1,800.
const TEXT_CHAR_BUDGET = 1800;

// Key sentences that MUST be visible on the canvas (semantic anchors).
const REQUIRED_PHRASES = [
  '界面替权威层下了判决',
  '权威层', '内核', '状态机', '看门狗',
  '只是投影',
  '镜子没有法槌',
  '23.8 秒',
  '15 秒',
  '回合中断，内核已收口',
  '内核一直在跑',
  '语义漂移',
  '缺席 ≠ 收口',
  '失效 III',
  '预闭合',
  '治理盲区',
  '局部全对 ≠ 全局对',
  '表现层只做投影，裁判权归还权威层'
];

app.commandLine.appendSwitch('force-device-scale-factor', String(isPreview ? 1 : dsf));
app.commandLine.appendSwitch('disable-lcd-text', '0');

function sleep(ms) { return new Promise((r) => setTimeout(r, ms)); }

let rawHtml = '';
try { rawHtml = fs.readFileSync(htmlPath, 'utf8'); } catch (_) { rawHtml = ''; }

function scanForbidden(haystack) {
  const hits = {};
  for (const token of FORBIDDEN) {
    const idx = haystack.indexOf(token);
    if (idx >= 0) {
      hits[token] = { count: haystack.split(token).length - 1, firstAt: idx };
    }
  }
  return hits;
}

app.on('window-all-closed', () => {});

app.whenReady().then(async () => {
  let exitCode = 0;
  const assertions = {
    mode: isPreview ? 'preview' : 'full',
    html: htmlPath,
    out: outPath,
    canvas: { w: CW, h: CH },
    window: { w: W, h: H },
    scale: SCALE,
    dsf: isPreview ? 1 : dsf,
    tests: {}
  };

  const win = new BrowserWindow({
    show: false,
    width: W,
    height: H,
    useContentSize: true,
    frame: false,
    webPreferences: {
      offscreen: true,
      sandbox: false,
      backgroundThrottling: false,
      contextIsolation: true
    }
  });

  try {
    await win.loadFile(htmlPath);
    await win.webContents.executeJavaScript('document.fonts.ready.then(() => 1)');

    if (isPreview) {
      // Scale the 2560x1600 canvas into the smaller window via CSS transform.
      await win.webContents.executeJavaScript(`(() => {
        const s = ${SCALE};
        const c = document.querySelector('.canvas');
        document.documentElement.style.width = '${W}px';
        document.documentElement.style.height = '${H}px';
        document.body.style.width = '${W}px';
        document.body.style.height = '${H}px';
        document.body.style.overflow = 'hidden';
        c.style.transformOrigin = '0 0';
        c.style.transform = 'scale(' + s + ')';
        return 1;
      })()`);
    }

    await sleep(600);
    await win.webContents.executeJavaScript('new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(1))))');

    if (!isPreview) {
      const metrics = await win.webContents.executeJavaScript(`(() => {
        const W = ${CW}, H = ${CH};
        const canvas = document.querySelector('.canvas');
        const canvasRect = canvas ? canvas.getBoundingClientRect() : null;
        const out = {
          innerWidth: window.innerWidth,
          innerHeight: window.innerHeight,
          docScrollWidth: document.documentElement.scrollWidth,
          docScrollHeight: document.documentElement.scrollHeight,
          bodyScrollWidth: document.body.scrollWidth,
          bodyScrollHeight: document.body.scrollHeight,
          canvasRect: canvasRect ? { left: canvasRect.left, top: canvasRect.top, right: canvasRect.right, bottom: canvasRect.bottom, width: canvasRect.width, height: canvasRect.height } : null,
          overflowEls: [],
          truncationEls: [],
          overlapEls: [],
          textLeaves: 0,
          boxes: []
        };
        // 1) any element whose rect sticks out of the 2560x1600 canvas box
        const all = Array.from(document.querySelectorAll('body *'));
        for (const el of all) {
          if (el.tagName === 'STYLE' || el.tagName === 'SCRIPT') continue;
          const r = el.getBoundingClientRect();
          if (r.width === 0 && r.height === 0) continue;
          const eps = 0.5;
          const over = (r.left < -eps) || (r.top < -eps) || (r.right > W + eps) || (r.bottom > H + eps);
          if (over) {
            out.overflowEls.push({
              tag: el.tagName.toLowerCase(),
              cls: (el.className && String(el.className).slice(0, 80)) || '',
              rect: { left: +r.left.toFixed(1), top: +r.top.toFixed(1), right: +r.right.toFixed(1), bottom: +r.bottom.toFixed(1) },
              text: (el.textContent || '').trim().slice(0, 40)
            });
          }
        }
        // 2) text truncation: scrollWidth/Height must not exceed client box by > 1px
        const sel = ${JSON.stringify(TEXT_SEL)};
        const nodes = Array.from(document.querySelectorAll(sel));
        for (const el of nodes) {
          const hasOwnText = Array.from(el.childNodes).some(n => n.nodeType === 3 && n.textContent.trim().length > 0);
          const isBox = /(^|\\\\s)(chip|rcpt|okrow|judge|drift|fail3|rc|auth|mirror|lfoot|kicker|ct|footer|banner|bh|rtitle|stackbar|sl)\\b/.test(String(el.className || '').trim());
          if (!hasOwnText && !isBox) continue;
          out.textLeaves++;
          const r = el.getBoundingClientRect();
          const sw = el.scrollWidth, cw = el.clientWidth, sh = el.scrollHeight, ch = el.clientHeight;
          if (sw > cw + 1 || sh > ch + 1) {
            out.truncationEls.push({
              tag: el.tagName.toLowerCase(),
              cls: (el.className && String(el.className).slice(0, 80)) || '',
              scrollW: sw, clientW: cw, scrollH: sh, clientH: ch,
              rect: { left: +r.left.toFixed(1), top: +r.top.toFixed(1), right: +r.right.toFixed(1), bottom: +r.bottom.toFixed(1) },
              text: (el.textContent || '').trim().slice(0, 50)
            });
          }
        }
        // 3) key box geometry for the record
        const boxSels = ['.col-l', '.col-m', '.col-r', '.auth', '.arrowbox', '.alabel', '.mirror', '.lfoot', '.tl', '.step.s1', '.step.s2', '.step.s3', '.mconn', '.judge', '.receipts', '.rcpt', '.oks', '.okrow', '.stackbar', '.drift', '.fail3', '.rc', '.chip', '.chip.blind', '.chips', '.banner', '.footer'];
        for (const s of boxSels) {
          const el = document.querySelector(s);
          if (!el) continue;
          const r = el.getBoundingClientRect();
          out.boxes.push({ sel: s, left: +r.left.toFixed(1), top: +r.top.toFixed(1), right: +r.right.toFixed(1), bottom: +r.bottom.toFixed(1), w: +r.width.toFixed(1), h: +r.height.toFixed(1) });
        }
        // 3b) sibling blocks inside the same container must not intersect (2D) —
        //      catches layout clipping / collapse, ignores side-by-side rows.
        out.overlapEls = [];
        const containers = ['.colbody', '.oks', '.chips', '.rc-grid', '.tl', '.stackbar'];
        for (const sel of containers) {
          for (const box of Array.from(document.querySelectorAll(sel))) {
            const kids = Array.from(box.children)
              .map((k) => ({ k, r: k.getBoundingClientRect() }))
              .filter((o) => o.r.width > 0 && o.r.height > 0);
            for (let i = 0; i < kids.length; i++) {
              for (let j = i + 1; j < kids.length; j++) {
                const a = kids[i].r, b = kids[j].r;
                const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left);
                const oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
                if (ox > 1 && oy > 1) {
                  out.overlapEls.push({
                    parent: sel,
                    a: (kids[i].k.className || kids[i].k.tagName).toString().slice(0, 50),
                    b: (kids[j].k.className || kids[j].k.tagName).toString().slice(0, 50),
                    overlap: { x: +ox.toFixed(1), y: +oy.toFixed(1) },
                    text: (kids[j].k.textContent || '').trim().slice(0, 40)
                  });
                }
              }
            }
          }
        }
        // 4) font size range actually used
        const fs = [];
        for (const el of all) {
          if (!el.textContent || !el.textContent.trim()) continue;
          const hasOwnText = Array.from(el.childNodes).some(n => n.nodeType === 3 && n.textContent.trim().length > 0);
          if (!hasOwnText) continue;
          const v = parseFloat(getComputedStyle(el).fontSize);
          if (v) fs.push(+v.toFixed(1));
        }
        out.minFontPx = fs.length ? Math.min(...fs) : null;
        out.maxFontPx = fs.length ? Math.max(...fs) : null;
        // 5) visible text extraction (innerText: excludes <style>/<script>, honours visibility)
        const raw = (document.body.innerText || '').replace(/\\u00a0/g, ' ');
        const flat = raw.replace(/[ \\t]+/g, ' ').replace(/\\s*\\n\\s*/g, ' ').trim();
        out.visibleText = flat;
        out.textChars = flat.replace(/\\s+/g, '').length;
        out.visibleTextWithSpaces = flat.length;
        out.visibleLines = raw.split('\\n').filter(s => s.trim().length > 0).length;
        return out;
      })()`);

      // forbidden scan: HTML source + extracted visible text
      const hitsHtml = scanForbidden(rawHtml);
      const hitsText = scanForbidden(metrics.visibleText || '');
      const merged = {};
      for (const k of new Set([...Object.keys(hitsHtml), ...Object.keys(hitsText)])) {
        merged[k] = {
          html: hitsHtml[k] ? hitsHtml[k].count : 0,
          text: hitsText[k] ? hitsText[k].count : 0
        };
      }
      const missingPhrases = REQUIRED_PHRASES.filter((p) => (metrics.visibleText || '').indexOf(p) < 0);

      assertions.forbidden_hits = merged;
      assertions.text_chars = metrics.textChars;
      assertions.text_chars_with_spaces = metrics.visibleTextWithSpaces;
      assertions.visible_lines = metrics.visibleLines;
      assertions.text_char_budget = TEXT_CHAR_BUDGET;
      assertions.forbidden_scanned = FORBIDDEN.length;
      assertions.required_phrases_missing = missingPhrases;
      assertions.metrics = metrics;

      const okScroll = metrics.docScrollWidth <= CW + 1 && metrics.docScrollHeight <= CH + 1 &&
                       metrics.bodyScrollWidth <= CW + 1 && metrics.bodyScrollHeight <= CH + 1;
      const okInner = metrics.innerWidth >= CW && metrics.innerHeight >= CH;
      const okOverflow = metrics.overflowEls.length === 0;
      const okTrunc = metrics.truncationEls.length === 0;
      const okNoOverlap = metrics.overlapEls.length === 0;
      const okForbidden = Object.keys(merged).length === 0;
      const okChars = metrics.textChars <= TEXT_CHAR_BUDGET;
      const okFontMin = metrics.minFontPx !== null && metrics.minFontPx >= 14;
      const okPhrases = missingPhrases.length === 0;
      const cRect = metrics.canvasRect;
      const okCanvasWhite = !!cRect && cRect.width === CW && cRect.height === CH;

      assertions.tests = {
        scroll_fits_canvas: okScroll,
        window_inner_at_least_canvas: okInner,
        zero_element_overflow: okOverflow,
        zero_text_truncation: okTrunc,
        zero_block_overlap: okNoOverlap,
        forbidden_zero: okForbidden,
        text_chars_within_budget: okChars,
        min_font_px_ge_14: okFontMin,
        required_phrases_present: okPhrases,
        canvas_is_2560x1600: okCanvasWhite
      };
      assertions.summary = {
        docScrollWidth: metrics.docScrollWidth,
        docScrollHeight: metrics.docScrollHeight,
        bodyScrollWidth: metrics.bodyScrollWidth,
        bodyScrollHeight: metrics.bodyScrollHeight,
        innerWidth: metrics.innerWidth,
        innerHeight: metrics.innerHeight,
        overflowCount: metrics.overflowEls.length,
        truncationCount: metrics.truncationEls.length,
        overlapCount: metrics.overlapEls.length,
        textLeavesChecked: metrics.textLeaves,
        minFontPx: metrics.minFontPx,
        maxFontPx: metrics.maxFontPx,
        textChars: metrics.textChars,
        textCharsWithSpaces: metrics.visibleTextWithSpaces,
        visibleLines: metrics.visibleLines,
        forbiddenHitCount: Object.keys(merged).length,
        missingPhraseCount: missingPhrases.length
      };
    }

    const img = await win.webContents.capturePage();
    const size = img.getSize();
    fs.writeFileSync(outPath, img.toPNG());
    assertions.pngSize = { width: size.width, height: size.height };
    assertions.pngBytes = fs.statSync(outPath).size;
    assertions.expectedPixelSize = isPreview ? { width: W, height: H } : { width: Math.round(CW * dsf), height: Math.round(CH * dsf) };

    const allGreen = isPreview ? true : Object.values(assertions.tests).every(Boolean);
    assertions.allGreen = allGreen;

    fs.writeFileSync(assertPath, JSON.stringify(assertions, null, 2), 'utf8');
    if (assertions.summary) console.log('ASSERTIONS ' + JSON.stringify(assertions.summary));
    console.log('TESTS ' + JSON.stringify(assertions.tests));
    console.log('PNG ' + JSON.stringify(assertions.pngSize) + ' bytes=' + assertions.pngBytes + ' allGreen=' + allGreen + ' mode=' + assertions.mode);
    if (!allGreen) exitCode = 2;
  } catch (e) {
    assertions.error = String((e && e.stack) || e);
    try { fs.writeFileSync(assertPath, JSON.stringify(assertions, null, 2), 'utf8'); } catch (_) {}
    console.log('ASSERTIONS_ERROR ' + String((e && e.stack) || e));
    exitCode = 3;
  }
  try { win.destroy(); } catch (_) {}
  app.exit(exitCode);
});
