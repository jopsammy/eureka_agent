# -*- coding: utf-8 -*-
"""f30 B3（D6）置换执行器 —— Ember 图标族落地 cherry（2026-10-18）。

步骤：
  1) 快照（仅首次）：21 个关联文件（18 置换目标 + 3 未动基线）字节级复制到 pre_change/ + SNAPSHOT_MANIFEST.txt(sha256)
     置换前核对每项现存尺寸（防目标漂移）
  2) 生成：tray ×3（PIL 直绘，从 final/brand_assets/mark_16.svg 几何派生；彩色/黑/白）
           cherry-text-logo.svg（从 Inter 转曲 lockup 派生，viewBox 收紧适配）
           → 先落 generated/（证据源）再复制到 cherry
  3) 置换：final 现成资产 14 件 + 生成件 4 件 → cherry 目标位（逐一复制；除目标外不动）
  4) 输出 hash_map.json（old→new sha256，全变化）

纪律：无子进程；deadline 120s；重跑安全（快照 guard：manifest 存在则保留最初快照；置换幂等）。
用法：python run_b3.py
"""
import hashlib
import json
import re
import shutil
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")

T0 = time.time()


def tick(label: str) -> None:
    dt = time.time() - T0
    assert dt < 120, f"deadline exceeded at {label} ({dt:.0f}s)"
    print(f"  [t={dt:5.1f}s] {label}")


B3 = Path(__file__).resolve().parent
FINAL = B3.parent / "b2_logo" / "final"
CHERRY = B3.parent.parent.parent / "cherry-studio-v1.9"
PRE = B3 / "pre_change"
GEN = B3 / "generated"
EVID = B3 / "evidence"

PRIMARY_RGBA = (0xC2, 0x41, 0x0C, 255)
ACCENT_RGBA = (0xF5, 0xA6, 0x23, 255)
BLACK_RGBA = (0, 0, 0, 255)
WHITE_RGBA = (255, 255, 255, 255)

# 置换映射：源（相对 FINAL）→ 目标（相对 CHERRY）
COPY_MAP = [
    ("icons/icon_16.png",   "build/icons/16x16.png"),
    ("icons/icon_24.png",   "build/icons/24x24.png"),
    ("icons/icon_32.png",   "build/icons/32x32.png"),
    ("icons/icon_48.png",   "build/icons/48x48.png"),
    ("icons/icon_64.png",   "build/icons/64x64.png"),
    ("icons/icon_128.png",  "build/icons/128x128.png"),
    ("icons/icon_256.png",  "build/icons/256x256.png"),
    ("icons/icon_512.png",  "build/icons/512x512.png"),
    ("icons/icon_1024.png", "build/icons/1024x1024.png"),
    ("icons/icon_1024.png", "build/icon.png"),
    ("icon.ico",            "build/icon.ico"),
    ("icon.icns",           "build/icon.icns"),
    ("icons/icon_1024.png", "build/logo.png"),
    ("icons/icon_1024.png", "src/renderer/src/assets/images/logo.png"),
]
# 生成件：源（相对 B3/generated）→ 目标（相对 CHERRY）
GEN_MAP = [
    ("tray_icon.png",       "build/tray_icon.png"),
    ("tray_icon_dark.png",  "build/tray_icon_dark.png"),
    ("tray_icon_light.png", "build/tray_icon_light.png"),
    ("cherry-text-logo.svg", "src/renderer/src/assets/images/cherry-text-logo.svg"),
]
BASELINE_EXTRA = [
    "build/entitlements.mac.plist",
    "build/nsis-installer.nsh",
    "src/renderer/src/assets/images/avatar.png",
]
ALL_SNAPSHOT = [t for _, t in COPY_MAP] + [t for _, t in GEN_MAP] + BASELINE_EXTRA

# 置换前现存尺寸核对（防目标漂移）
PRE_EXPECT_SIZE = {
    "build/icons/16x16.png": (16, 16), "build/icons/24x24.png": (24, 24),
    "build/icons/32x32.png": (32, 32), "build/icons/48x48.png": (48, 48),
    "build/icons/64x64.png": (64, 64), "build/icons/128x128.png": (128, 128),
    "build/icons/256x256.png": (256, 256), "build/icons/512x512.png": (512, 512),
    "build/icons/1024x1024.png": (1024, 1024),
    "build/icon.png": (1024, 1024), "build/logo.png": (1024, 1024),
    "src/renderer/src/assets/images/logo.png": (1024, 1024),
    "build/tray_icon.png": (66, 66),
    "build/tray_icon_dark.png": (63, 66),
    "build/tray_icon_light.png": (63, 66),
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


# ---------------------------------------------------------------- tray / textlogo 生成

def parse_mark16_geo():
    t = (FINAL / "brand_assets" / "mark_16.svg").read_text(encoding="utf-8")
    bars = [(float(a), float(b), float(c), float(d), float(e)) for a, b, c, d, e in re.findall(
        r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)" rx="([\d.]+)"', t)]
    m = re.search(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)"', t)
    assert len(bars) == 4 and m, "mark_16 geometry parse failed"
    return bars, (float(m.group(1)), float(m.group(2)), float(m.group(3)))


def render_mark(cw: int, ch: int, bars, dot, fill, dot_fill) -> Image.Image:
    ss = min(16, max(2, 2048 // max(cw, ch)))
    W = cw * ss
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = W / 96.0
    for (x, y, w, h, rx) in bars:
        d.rounded_rectangle([x * s, y * s, (x + w) * s, (y + h) * s], radius=max(1, round(rx * s)), fill=fill)
    cx, cy, r = dot
    d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], fill=dot_fill)
    sq = img.resize((cw, cw), Image.LANCZOS)
    if ch == cw:
        return sq
    out = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    out.paste(sq, (0, round((ch - cw) / 2)))
    return out


def build_text_logo() -> str:
    lock = (FINAL / "brand_assets" / "logo-lockup-ember-curves.svg").read_text(encoding="utf-8")
    paths = re.findall(r'<path fill="([^"]+)" d="([^"]+)"/>', lock)
    assert len(paths) == 2 and paths[0][0] == "#C2410C" and paths[1][0] == "#5C6472", "lockup paths unexpected"
    m = re.search(r'(<g transform="translate\(24,22\)">.*</g>)', lock, re.S)  # greedy: outer group close
    assert m, "mark group not found in lockup"
    mark_group = m.group(1)
    assert mark_group.count("<g ") == mark_group.count("</g>") == 2, "unbalanced mark group"
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="32 30 421 80" width="421" height="80" role="img" aria-label="Eureka Agent">
  <title>Eureka Agent — text logo (Ember, Inter outlines)</title>
  <desc>Adapted from the final Ember lockup (wordmark = Inter outlines, OFL-1.1) for the npx-search empty state; viewBox tightened to content + 6px padding. Pure vector, no external references. Deep-theme note: mark and "Eureka" stay vivid on dark backgrounds; the "Agent" grey (#5C6472) is mid-visible there by design.</desc>
  {mark_group}
  <path fill="#C2410C" d="{paths[0][1]}"/>
  <path fill="#5C6472" d="{paths[1][1]}"/>
</svg>
'''


# ---------------------------------------------------------------- main

def main() -> int:
    PRE.mkdir(parents=True, exist_ok=True)
    GEN.mkdir(parents=True, exist_ok=True)
    EVID.mkdir(parents=True, exist_ok=True)
    manifest = PRE / "SNAPSHOT_MANIFEST.txt"
    old_hashes = {}

    # ---- 1) 快照（guard：仅首次）----
    if manifest.exists():
        print("[snapshot] manifest exists -> keep original snapshot (skip)")
        for line in manifest.read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                h, rel = line.split(None, 1)
                old_hashes[rel.strip()] = h
    else:
        print("[snapshot] first run -> snapshot 21 files")
        for rel in ALL_SNAPSHOT:
            src = CHERRY / rel
            assert src.exists(), f"missing pre-change file: {rel}"
            if rel in PRE_EXPECT_SIZE:
                im = Image.open(src)
                assert im.size == PRE_EXPECT_SIZE[rel], f"{rel}: pre-size {im.size} != {PRE_EXPECT_SIZE[rel]}"
            dst = PRE / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            old_hashes[rel] = sha256(src)
        lines = [f"# f30 b3_assets 快照清单（置换前, {time.strftime('%Y-%m-%d %H:%M:%S')}）",
                 "# format: sha256  <cherry-relative-path>"]
        lines += [f"{old_hashes[rel]}  {rel}" for rel in ALL_SNAPSHOT]
        manifest.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"  [snapshot] {len(ALL_SNAPSHOT)} files -> {PRE}")
    tick("snapshot")

    # ---- 2) 生成件 ----
    bars, dot = parse_mark16_geo()
    render_mark(66, 66, bars, dot, PRIMARY_RGBA, ACCENT_RGBA).save(GEN / "tray_icon.png", "PNG")
    render_mark(63, 66, bars, dot, BLACK_RGBA, BLACK_RGBA).save(GEN / "tray_icon_dark.png", "PNG")
    render_mark(63, 66, bars, dot, WHITE_RGBA, WHITE_RGBA).save(GEN / "tray_icon_light.png", "PNG")
    (GEN / "cherry-text-logo.svg").write_text(build_text_logo(), encoding="utf-8")
    print(f"  [generated] tray_icon.png(66x66,color) / dark(63x66,black) / light(63x66,white) / cherry-text-logo.svg")
    tick("generate")

    # ---- 3) 置换 ----
    n = 0
    for src_rel, dst_rel in COPY_MAP:
        shutil.copy2(FINAL / src_rel, CHERRY / dst_rel)
        n += 1
    for src_rel, dst_rel in GEN_MAP:
        shutil.copy2(GEN / src_rel, CHERRY / dst_rel)
        n += 1
    print(f"  [replace] {n} files written into cherry")
    tick("replace")

    # ---- 4) hash_map ----
    hmap = {"generated": time.strftime("%Y-%m-%d %H:%M:%S"), "cherry": str(CHERRY), "targets": {}}
    all_changed = True
    for rel in [t for _, t in COPY_MAP] + [t for _, t in GEN_MAP]:
        new_h = sha256(CHERRY / rel)
        old_h = old_hashes[rel]
        changed = new_h != old_h
        all_changed = all_changed and changed
        hmap["targets"][rel] = {"old_sha256": old_h, "new_sha256": new_h, "changed": changed}
    hmap["all_changed"] = all_changed
    (EVID / "hash_map.json").write_text(json.dumps(hmap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"  [hash_map] {len(hmap['targets'])} targets | all_changed = {all_changed}")
    for rel, e in hmap["targets"].items():
        print(f"    {'OK ' if e['changed'] else 'SAME'} {rel} | {e['old_sha256'][:12]}.. -> {e['new_sha256'][:12]}..")
    assert all_changed, "some targets did not change!"
    tick("hash_map")

    print(f"\nDONE in {time.time() - T0:.1f}s. Next: python verify_b3.py --mode red / --mode green")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
