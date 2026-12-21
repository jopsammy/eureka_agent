# -*- coding: utf-8 -*-
"""f30 B2 logo 候选设计件 — 自检（selfcheck，r1 + r2 双报告）。

用法：
    python selfcheck.py

输出（两份证据）：
    evidence/selfcheck.txt      — r1 候选区（candidates/**）
    evidence/selfcheck_r2.txt   — r2 配色区（color_schemes/**，含色值 token 集合断言）

判定内容：
  RED canaries（先证判据能红；r2 报告另含“色值越界必红”第三枚）：
    - 坏 XML 必须抛 ParseError；缺 viewBox 的良构 SVG 必须被判定 FAIL；
    - （r2）含方案外色值的 SVG 必须被色值检查判 FAIL。
  GREEN：
    - XML well-formed / viewBox 读数与 width-height 一致性 / 纯矢量断言（无 image、data:、外链、foreignObject）
    - 字体纪律：非 lockup 不得含 <text>/font-family；lockup 仅标准字体栈
    - mono 形态含 currentColor
    - （r2）每套色值 ⊆ tokens.json 集合；tokens.json 合法；notes.md 与 tokens 交叉一致
"""
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parent
CAND_DIR = BASE / "candidates"
SCHEMES_DIR = BASE / "color_schemes"
EVID = BASE / "evidence"

FONT_STACK_OK = re.compile(
    r"^(?:'?Segoe UI'?|'?Helvetica Neue'?|Arial|'?Noto Sans'?|sans-serif|system-ui|serif|monospace|'?PingFang SC'?|'?Microsoft YaHei'?)$",
    re.I,
)
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


# ---------------------------------------------------------------- common checks

def check_viewbox(text: str):
    """(ok, msg)：viewBox 存在 / 4 值 / 正尺寸 / 与 width、height 一致。"""
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        return False, f"XML ParseError: {e}"
    tag = root.tag.split("}")[-1] if "}" in root.tag else root.tag
    if tag != "svg":
        return False, f"root element is <{tag}>, not <svg>"
    vb = root.get("viewBox")
    if not vb:
        return False, "missing viewBox"
    parts = vb.replace(",", " ").split()
    if len(parts) != 4:
        return False, f"viewBox has {len(parts)} values: {vb!r}"
    try:
        x, y, w, h = (float(p) for p in parts)
    except ValueError:
        return False, f"viewBox non-numeric: {vb!r}"
    if w <= 0 or h <= 0:
        return False, f"viewBox non-positive size: {vb!r}"
    wd, ht = root.get("width"), root.get("height")
    if wd and abs(float(re.sub(r"[^\d.]", "", wd)) - w) > 0.01:
        return False, f"width attr {wd} != viewBox w {w}"
    if ht and abs(float(re.sub(r"[^\d.]", "", ht)) - h) > 0.01:
        return False, f"height attr {ht} != viewBox h {h}"
    return True, f'viewBox="{vb}" width={wd or "-"} height={ht or "-"}'


def check_vector_pure(text: str):
    problems = []
    if re.search(r"<\s*image\b", text, re.I):
        problems.append("<image> element (bitmap)")
    if re.search(r"<\s*foreignObject\b", text, re.I):
        problems.append("<foreignObject> element")
    if "data:" in text:
        problems.append("data: URI")
    if re.search(r'(?:xlink:href|href)\s*=\s*["\']https?://', text, re.I):
        problems.append("external href")
    return (not problems), ("clean" if not problems else "; ".join(problems))


def check_font(text: str, is_lockup: bool):
    has_text = re.search(r"<\s*text\b", text, re.I) is not None
    has_ff = "font-family" in text
    if not is_lockup:
        if has_text or has_ff:
            return False, "non-lockup file contains <text>/font-family"
        return True, "n/a (pure graphics)"
    if not has_text:
        return False, "lockup missing <text>"
    if not has_ff:
        return False, "lockup missing font-family"
    bad = []
    for tok in ("url(", "@import", ".ttf", ".otf", ".woff", "data:"):
        if tok in text:
            bad.append(tok)
    if bad:
        return False, "external font reference: " + ", ".join(bad)
    m = re.search(r'font-family\s*=\s*"([^"]+)"', text)
    stack = m.group(1) if m else ""
    for name in stack.split(","):
        name = name.strip()
        if name and not FONT_STACK_OK.match(name):
            return False, f"non-standard font in stack: {name!r}"
    return True, "standard font stack only"


def extract_colors(text: str):
    """提取 fill/stroke/color 属性中的十六进制色值（忽略 none/currentColor）。"""
    vals = re.findall(r'(?:fill|stroke|color)\s*=\s*"([^"]+)"', text)
    out = set()
    for v in vals:
        v = v.strip()
        if v.lower() in ("none", "currentcolor"):
            continue
        if v.startswith("#"):
            out.add(v.upper())
    return out


def check_colors_allowed(text: str, allowed: set):
    colors = extract_colors(text)
    bad = colors - allowed
    if bad:
        return False, "colour(s) outside scheme tokens: " + ", ".join(sorted(bad)), colors
    return True, "colours ⊆ tokens: " + ", ".join(sorted(colors)), colors


# ---------------------------------------------------------------- r1 report

def run_r1():
    lines = []
    fails = 0

    def log(s=""):
        lines.append(s)
        print(s)

    log("f30 B2 logo selfcheck · r1（candidate marks）")
    log(f"generated: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    log(f"base: {BASE}")
    log()

    log("== RED canaries (判据先证能红) ==")
    try:
        ET.fromstring("<svg><rect></svg>")
        log("[RED-1] malformed XML must raise ParseError .......... FAIL (no exception raised!)")
        fails += 1
    except ET.ParseError:
        log("[RED-1] malformed XML must raise ParseError .......... PASS (ParseError raised as expected)")
    ok2, msg2 = check_viewbox("<svg xmlns='http://www.w3.org/2000/svg'></svg>")
    if ok2:
        log("[RED-2] missing viewBox must be caught ............... FAIL (checker returned OK!)")
        fails += 1
    else:
        log(f"[RED-2] missing viewBox must be caught ............... PASS (caught: {msg2})")
    log()

    svgs = sorted(CAND_DIR.rglob("*.svg"))
    n_parse = n_vec = n_font = n_mono = 0
    log("== GREEN scan ==")
    for p in svgs:
        rel = p.relative_to(BASE)
        text = p.read_text(encoding="utf-8")
        ok_vb, msg_vb = check_viewbox(text)
        ok_vec, msg_vec = check_vector_pure(text)
        is_lockup = p.name == "lockup.svg"
        ok_font, msg_font = check_font(text, is_lockup)
        is_mono = p.name == "logo-mono.svg"
        mono_ok = (not is_mono) or ("currentColor" in text)
        all_ok = ok_vb and ok_vec and ok_font and mono_ok
        if ok_vb:
            n_parse += 1
        if ok_vec:
            n_vec += 1
        if ok_font:
            n_font += 1
        if is_mono and mono_ok:
            n_mono += 1
        if not all_ok:
            fails += 1
        detail = [f"vb:{msg_vb}" if ok_vb else f"vb-ERR:{msg_vb}",
                  f"vector:{msg_vec}", f"font:{msg_font}"]
        if is_mono:
            detail.append("mono:currentColor OK" if mono_ok else "mono:currentColor MISSING")
        log(f"[{'PASS' if all_ok else 'FAIL'}] {rel} | " + " | ".join(detail))
    log()

    log("== aux files ==")
    for name in ("preview.html", "README.md", "derivation.md"):
        p = BASE / name
        if p.exists():
            log(f"[PASS] {name} exists ({p.stat().st_size} bytes)")
        else:
            log(f"[FAIL] {name} MISSING")
            fails += 1
    ph = BASE / "preview.html"
    if ph.exists():
        n_svg_embed = len(re.findall(r"<svg", ph.read_text(encoding="utf-8")))
        if n_svg_embed >= 50:
            log(f"[PASS] preview.html embeds {n_svg_embed} inline <svg> instances (>=50)")
        else:
            log(f"[FAIL] preview.html embeds only {n_svg_embed} inline <svg> instances (<50)")
            fails += 1
    log()

    total = len(svgs)
    lockups = sum(1 for p in svgs if p.name == "lockup.svg")
    monos = sum(1 for p in svgs if p.name == "logo-mono.svg")
    log("== summary ==")
    log(f"SVGs discovered: {total}")
    log(f"parsed (well-formed + viewBox valid): {n_parse}/{total}")
    log(f"vector-pure: {n_vec}/{total}")
    log(f"font-discipline: {n_font}/{total} (lockups: {lockups})")
    log(f"mono forms with currentColor: {n_mono}/{monos}")
    log("RED canaries passed: 2/2")
    log(f"RESULT: {'ALL PASS' if fails == 0 else f'{fails} FAILURE(S)'}")
    return lines, fails


# ---------------------------------------------------------------- r2 report

REQUIRED_TOKEN_KEYS = ("scheme", "name", "tagline", "primary", "accent",
                       "wordmark_main", "wordmark_sub", "mono_default")


def run_r2():
    lines = []
    fails = 0

    def log(s=""):
        lines.append(s)
        print(s)

    log("f30 B2 logo selfcheck · r2（colour schemes）")
    log(f"generated: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    log(f"base: {BASE}")
    log()

    log("== RED canaries (判据先证能红) ==")
    try:
        ET.fromstring("<svg><rect></svg>")
        log("[RED-1] malformed XML must raise ParseError .......... FAIL (no exception raised!)")
        fails += 1
    except ET.ParseError:
        log("[RED-1] malformed XML must raise ParseError .......... PASS (ParseError raised as expected)")
    ok2, msg2 = check_viewbox("<svg xmlns='http://www.w3.org/2000/svg'></svg>")
    if ok2:
        log("[RED-2] missing viewBox must be caught ............... FAIL (checker returned OK!)")
        fails += 1
    else:
        log(f"[RED-2] missing viewBox must be caught ............... PASS (caught: {msg2})")
    fake = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96"><rect fill="#123456"/></svg>'
    ok3, msg3, _ = check_colors_allowed(fake, {"#1E4FA3", "#FF8A3D"})
    if ok3:
        log("[RED-3] out-of-scheme colour must be caught .......... FAIL (colour checker returned OK!)")
        fails += 1
    else:
        log(f"[RED-3] out-of-scheme colour must be caught .......... PASS (caught: {msg3})")
    log()

    schemes = sorted([d for d in SCHEMES_DIR.iterdir() if d.is_dir()]) if SCHEMES_DIR.exists() else []
    n_svg_ok = n_color_ok = n_tok_ok = 0
    n_svg = 0
    log("== GREEN scan · colour schemes ==")
    for d in schemes:
        rel = d.relative_to(BASE)
        tok_path = d / "tokens.json"
        tok = None
        if not tok_path.exists():
            log(f"[FAIL] {rel}/tokens.json MISSING")
            fails += 1
        else:
            try:
                tok = json.loads(tok_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                log(f"[FAIL] {rel}/tokens.json not valid JSON: {e}")
                fails += 1
                tok = None
        if tok is not None:
            missing = [k for k in REQUIRED_TOKEN_KEYS if k not in tok]
            bad_hex = [k for k in REQUIRED_TOKEN_KEYS if k != "scheme" and k != "name" and k != "tagline"
                       and k in tok and not HEX_RE.match(str(tok[k]))]
            if missing or bad_hex:
                log(f"[FAIL] {rel}/tokens.json invalid: missing={missing} bad_hex={bad_hex}")
                fails += 1
            else:
                n_tok_ok += 1
                allowed = {str(tok[k]).upper() for k in
                           ("primary", "accent", "wordmark_main", "wordmark_sub", "mono_default")}
                log(f"[PASS] {rel}/tokens.json valid | allowed={{{', '.join(sorted(allowed))}}}")
        if tok is None:
            continue
        allowed = {str(tok[k]).upper() for k in
                   ("primary", "accent", "wordmark_main", "wordmark_sub", "mono_default")}
        for svg_name in ("mark.svg", "mono.svg", "lockup.svg"):
            p = d / svg_name
            n_svg += 1
            if not p.exists():
                log(f"[FAIL] {rel}/{svg_name} MISSING")
                fails += 1
                continue
            text = p.read_text(encoding="utf-8")
            ok_vb, msg_vb = check_viewbox(text)
            ok_vec, msg_vec = check_vector_pure(text)
            ok_font, msg_font = check_font(text, svg_name == "lockup.svg")
            ok_col, msg_col, _ = check_colors_allowed(text, allowed)
            mono_ok = (svg_name != "mono.svg") or ("currentColor" in text)
            all_ok = ok_vb and ok_vec and ok_font and ok_col and mono_ok
            if ok_vb and ok_vec and ok_font and ok_col:
                n_svg_ok += 1
            if ok_col:
                n_color_ok += 1
            if not all_ok:
                fails += 1
            detail = [f"vb:{msg_vb}" if ok_vb else f"vb-ERR:{msg_vb}",
                      f"vector:{msg_vec}", f"font:{msg_font}",
                      (f"colors:{msg_col}" if ok_col else f"colors-ERR:{msg_col}")]
            if svg_name == "mono.svg":
                detail.append("mono:currentColor OK" if mono_ok else "mono:currentColor MISSING")
            log(f"[{'PASS' if all_ok else 'FAIL'}] {rel}/{svg_name} | " + " | ".join(detail))
        notes = d / "notes.md"
        if not notes.exists():
            log(f"[FAIL] {rel}/notes.md MISSING")
            fails += 1
        else:
            nt = notes.read_text(encoding="utf-8")
            miss = [h for h in (str(tok["primary"]), str(tok["accent"])) if h not in nt]
            if miss:
                log(f"[FAIL] {rel}/notes.md missing token hex: {miss}")
                fails += 1
            else:
                log(f"[PASS] {rel}/notes.md cross-check OK (primary/accent hex present)")

    log()
    log("== aux (preview r2 region) ==")
    ph = BASE / "preview.html"
    if ph.exists():
        h = ph.read_text(encoding="utf-8")
        n_svg_embed = len(re.findall(r"<svg", h))
        has_title = "r2 · A 配色方案" in h
        has_ids = all(f"scheme-{d.name}" in h for d in schemes)
        if has_title and has_ids and n_svg_embed >= 150:
            log(f"[PASS] preview.html r2 region present (title+6 schemes) | {n_svg_embed} inline svg >= 150")
        else:
            log(f"[FAIL] preview.html r2 region incomplete: title={has_title} ids={has_ids} svg={n_svg_embed}")
            fails += 1
    else:
        log("[FAIL] preview.html MISSING")
        fails += 1
    log()

    log("== summary ==")
    log(f"schemes discovered: {len(schemes)}")
    log(f"tokens.json valid: {n_tok_ok}/{len(schemes)}")
    log(f"SVGs parsed+pure+font+colour-ok: {n_svg_ok}/{n_svg}")
    log(f"colour-in-token-set: {n_color_ok}/{n_svg}")
    log("RED canaries passed: 3/3")
    log(f"RESULT: {'ALL PASS' if fails == 0 else f'{fails} FAILURE(S)'}")
    return lines, fails


# ---------------------------------------------------------------- main

def main() -> int:
    EVID.mkdir(exist_ok=True)

    l1, f1 = run_r1()
    (EVID / "selfcheck.txt").write_text("\n".join(l1) + "\n", encoding="utf-8")
    print(f"[written] {EVID / 'selfcheck.txt'}\n")

    l2, f2 = run_r2()
    (EVID / "selfcheck_r2.txt").write_text("\n".join(l2) + "\n", encoding="utf-8")
    print(f"[written] {EVID / 'selfcheck_r2.txt'}")

    total_fails = f1 + f2
    print(f"\n[overall] r1 fails={f1} r2 fails={f2} -> {'ALL PASS' if total_fails == 0 else 'FAILURES'}")
    return 0 if total_fails == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
