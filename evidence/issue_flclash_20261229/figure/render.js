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

const CANVAS_SEL = '.canvas';
const TEXT_SEL =
  '.col-title, .col-rule, .layer, .lname, .len, .ldesc, .flabel, .mirror-text .mt1, .mirror-text .mt2, .mirror-text .mt3, ' +
  '.q-cn, .q-en, .tl-time, .tl-name, .tl-desc, .metric, .mnum, .mlabel, .receipt, .rhead, .rname, .ren, .rline, ' +
  '.lc-tag, .lc-title, .lc-desc, .dr-title, .drift li, .patches, .rootcause, .rc-t, .rc-cn, .rc-en, ' +
  '.fail3 .ft, .fail3 .fen, .fail3 .fsrc, ' +
  '.chip, .cname, .cdesc, .blindspot, .bsT, .bsD, .bsEn, .bmain, .ben, .footer .fleft, .footer .fright, ' +
  'h1, .subtitle-en, .kicker, .footer, .band-title, .receipts-title, .receipts';

// Pin device scale factor so capturePage() pixels == window CSS px.
// (This host defaults to a 1.5 device scale factor; without pinning, a 1200px
//  window would capture as 1800px.)
app.commandLine.appendSwitch('force-device-scale-factor', String(isPreview ? 1 : dsf));
app.commandLine.appendSwitch('disable-lcd-text', '0');

function sleep(ms) { return new Promise((r) => setTimeout(r, ms)); }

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
        const c = document.querySelector(${JSON.stringify(CANVAS_SEL)});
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
        const canvas = document.querySelector(${JSON.stringify(CANVAS_SEL)});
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
          const isBox = /(^|\\s)(col-title|layer|metric|receipt|lc-tag|chip|blindspot|bmain|footer|kicker|tl-desc|drift li|mirror-text|patches|rootcause|receipts-title)/.test(String(el.className || ''));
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
        const boxSels = ['.col-left', '.col-mid', '.col-right', '.receipts', '.banner', '.chips-row', '.footer', '.rootcause', '.patches', '.fail3'];
        for (const s of boxSels) {
          const el = document.querySelector(s);
          if (!el) continue;
          const r = el.getBoundingClientRect();
          out.boxes.push({ sel: s, left: +r.left.toFixed(1), top: +r.top.toFixed(1), right: +r.right.toFixed(1), bottom: +r.bottom.toFixed(1), w: +r.width.toFixed(1), h: +r.height.toFixed(1) });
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
        return out;
      })()`);

      assertions.metrics = metrics;

      const okScroll = metrics.docScrollWidth <= CW + 1 && metrics.docScrollHeight <= CH + 1 &&
                       metrics.bodyScrollWidth <= CW + 1 && metrics.bodyScrollHeight <= CH + 1;
      const okInner = metrics.innerWidth >= CW && metrics.innerHeight >= CH;
      const okOverflow = metrics.overflowEls.length === 0;
      const okTrunc = metrics.truncationEls.length === 0;

      assertions.tests = {
        scroll_fits_canvas: okScroll,
        window_inner_at_least_canvas: okInner,
        zero_element_overflow: okOverflow,
        zero_text_truncation: okTrunc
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
        textLeavesChecked: metrics.textLeaves,
        minFontPx: metrics.minFontPx,
        maxFontPx: metrics.maxFontPx
      };
    }

    const img = await win.webContents.capturePage();
    const size = img.getSize();
    fs.writeFileSync(outPath, img.toPNG());
    assertions.pngSize = { width: size.width, height: size.height };
    assertions.pngBytes = fs.statSync(outPath).size;
    assertions.expectedPixelSize = isPreview ? { width: W, height: H } : { width: Math.round(CW * dsf), height: Math.round(CH * dsf) };

    const allGreen = isPreview ? true : (assertions.tests.scroll_fits_canvas && assertions.tests.window_inner_at_least_canvas && assertions.tests.zero_element_overflow && assertions.tests.zero_text_truncation);
    assertions.allGreen = allGreen;

    fs.writeFileSync(assertPath, JSON.stringify(assertions, null, 2), 'utf8');
    if (assertions.summary) console.log('ASSERTIONS ' + JSON.stringify(assertions.summary));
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
