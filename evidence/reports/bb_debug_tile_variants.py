"""debug-blackbox-bringup-frames · Part 4 贴片本体归因（在页 canvas 直测，不经 CSS 合成）。

Part 3 H 对照实测：现贴片（黑底 + normal + opacity 1）区域 meanLuma=1.2、p99=23
——贴片本身几乎全黑。本脚本在页内用 canvas 逐变体直测，分离是哪个 SVG 成分把它压黑：

  A 现值      : feTurbulence + feColorMatrix type=sRGB + feComponentTransfer(3,-1.2)
  B 裸湍流    : feTurbulence
  C 无sRGB矩阵: feTurbulence + feComponentTransfer(3,-1.2)
  D sRGB交错  : feTurbulence + sRGB矩阵 + transfer（顺序与 A 相同但显式 color-interpolation-filters）
  E 显式sRGB  : feTurbulence + color-interpolation-filters="sRGB"（经典雪花写法）

判据：meanLuma / p99 / 亮像素(>128) 占比。裸湍流若亮 ⇒ 压黑发生在 transfer 或矩阵环节。
"""

import json
import urllib.request

from websockets.sync.client import connect

BG = "0.85"
SVGS = {
    "A_current": "<feTurbulence type='turbulence' baseFrequency='0.85' numOctaves='1' stitchTiles='stitch'/><feColorMatrix type='sRGB'/><feComponentTransfer><feFuncR type='linear' slope='3' intercept='-1.2'/><feFuncG type='linear' slope='3' intercept='-1.2'/><feFuncB type='linear' slope='3' intercept='-1.2'/></feComponentTransfer>",
    "B_turbulence_only": "<feTurbulence type='turbulence' baseFrequency='0.85' numOctaves='1' stitchTiles='stitch'/>",
    "C_no_srgb_matrix": "<feTurbulence type='turbulence' baseFrequency='0.85' numOctaves='1' stitchTiles='stitch'/><feComponentTransfer><feFuncR type='linear' slope='3' intercept='-1.2'/><feFuncG type='linear' slope='3' intercept='-1.2'/><feFuncB type='linear' slope='3' intercept='-1.2'/></feComponentTransfer>",
    "D_srgb_then_transfer": "<feTurbulence type='turbulence' baseFrequency='0.85' numOctaves='1' stitchTiles='stitch'/><feColorMatrix type='sRGB'/><feComponentTransfer><feFuncR type='linear' slope='3' intercept='-1.2'/><feFuncG type='linear' slope='3' intercept='-1.2'/><feFuncB type='linear' slope='3' intercept='-1.2'/></feComponentTransfer>",
    "E_explicit_srgb": "<feTurbulence type='turbulence' baseFrequency='0.85' numOctaves='1' stitchTiles='stitch'/>",
}


def svg_of(key: str, body: str) -> str:
    extra = " color-interpolation-filters='sRGB'" if key == "E_explicit_srgb" else ""
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='120' height='120'>"
            f"<filter id='n'{extra}>{body}</filter>"
            f"<rect width='120' height='120' filter='url(%23n)'/></svg>")


MEASURE = """
(() => {
  const imgs = %s;
  const out = {};
  const cv = document.createElement('canvas');
  cv.width = 120; cv.height = 120;
  const cx = cv.getContext('2d', { willReadFrequently: true });
  for (const k in imgs) {
    const im = new Image();
    im.src = 'data:image/svg+xml,' + imgs[k];
    out[k] = { loaded: im.complete && im.naturalWidth > 0, w: im.naturalWidth, h: im.naturalHeight, src: imgs[k].length };
    window.__imgs = window.__imgs || {};
    window.__imgs[k] = im;
  }
  window.__cv = cv; window.__cx = cx;
  return JSON.stringify(out);
})()
"""

STATS = """
(() => {
  const out = {};
  const cv = window.__cv, cx = window.__cx;
  for (const k in window.__imgs) {
    const im = window.__imgs[k];
    cx.fillStyle = '#000'; cx.fillRect(0, 0, 120, 120);
    try { cx.drawImage(im, 0, 0); } catch (e) { out[k] = { error: String(e).slice(0, 60) }; continue; }
    const d = cx.getImageData(0, 0, 120, 120).data;
    let sum = 0, n = 0, bright = 0; const ls = [];
    for (let i = 0; i < d.length; i += 4) {
      const l = (d[i] * 0.299 + d[i + 1] * 0.587 + d[i + 2] * 0.114);
      sum += l; n++; ls.push(l); if (l > 128) bright++;
      if (d[i + 3] < 250) out[k + '_alpha_lt250'] = (out[k + '_alpha_lt250'] || 0) + 1;
    }
    ls.sort((a, b) => a - b);
    out[k] = { meanLuma: +(sum / n).toFixed(1), p99: +ls[Math.floor(n * 0.99)].toFixed(0),
               brightPct: +(100 * bright / n).toFixed(1), min: +ls[0].toFixed(0), max: +ls[n - 1].toFixed(0) };
  }
  return JSON.stringify(out);
})()
"""


def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    srcs = {k: svg_of(k, v) for k, v in SVGS.items()}
    with connect(page["webSocketDebuggerUrl"], max_size=8 * 1024 * 1024) as ws:
        ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                            "params": {"expression": MEASURE % json.dumps(srcs), "returnByValue": True}}))
        while True:
            m = json.loads(ws.recv())
            if m.get("id") == 1:
                print("LOAD:", m["result"]["result"]["value"])
                break
        ws.send(json.dumps({"id": 2, "method": "Runtime.evaluate",
                            "params": {"expression": "new Promise(r => setTimeout(() => r('ok'), 800))",
                                       "awaitPromise": True, "returnByValue": True}}))
        while True:
            m = json.loads(ws.recv())
            if m.get("id") == 2:
                break
        ws.send(json.dumps({"id": 3, "method": "Runtime.evaluate",
                            "params": {"expression": STATS, "returnByValue": True}}))
        while True:
            m = json.loads(ws.recv())
            if m.get("id") == 3:
                print("STATS:", json.dumps(json.loads(m["result"]["result"]["value"]), ensure_ascii=False, indent=1))
                return


main()
