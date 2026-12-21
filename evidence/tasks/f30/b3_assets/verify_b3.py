# -*- coding: utf-8 -*-
"""f30 B3（D6）置换验证器 —— 通道 A（红先证 + 全量正向）。

用法：
    python verify_b3.py --mode red      # 反事实断言：故意用错误期望跑检查器，期望 AssertionError（证明判据能红）
    python verify_b3.py --mode green    # 全量正向断言（hash / 尺寸 / ico·icns 往返 / tray 色彩 / 静态核验）

输出：evidence/red_run.txt / evidence/green_run.txt（stdout 同款）
纪律：无子进程；deadline 120s；只读（不写 cherry）。
"""
import hashlib
import io
import json
import struct
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

T0 = time.time()
BASE = Path(__file__).resolve().parent
CHERRY = BASE.parent.parent.parent / "cherry-studio-v1.9"
EVID = BASE / "evidence"
PRE = BASE / "pre_change"

MODE = "green"
if "--mode" in sys.argv:
    MODE = sys.argv[sys.argv.index("--mode") + 1]

lines = []


def log(s: str = "") -> None:
    lines.append(s)
    print(s)


def tick(label: str) -> None:
    dt = time.time() - T0
    assert dt < 120, f"deadline exceeded at {label} ({dt:.0f}s)"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


hmap = json.loads((EVID / "hash_map.json").read_text(encoding="utf-8"))
NEW_H = {rel: e["new_sha256"] for rel, e in hmap["targets"].items()}
OLD_H = {rel: e["old_sha256"] for rel, e in hmap["targets"].items()}

# 快照清单（含未动基线）
SNAP_H = {}
manifest = (PRE / "SNAPSHOT_MANIFEST.txt").read_text(encoding="utf-8")
for line in manifest.splitlines():
    if line and not line.startswith("#"):
        h, rel = line.split(None, 1)
        SNAP_H[rel.strip()] = h
BASELINE_EXTRA = [
    "build/entitlements.mac.plist",
    "build/nsis-installer.nsh",
    "src/renderer/src/assets/images/avatar.png",
]

ICON_EXPECT = {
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


def parse_ico(b: bytes):
    if len(b) < 6 or b[:4] != b"\x00\x00\x01\x00":
        return False, "bad ICO magic", []
    count = struct.unpack_from("<H", b, 4)[0]
    if 6 + 16 * count > len(b):
        return False, "truncated directory", []
    entries = []
    for i in range(count):
        w, h, _c, _r, planes, bpp, dsize, doff = struct.unpack_from("<BBBBHHII", b, 6 + 16 * i)
        w, h = w or 256, h or 256
        if planes != 1 or bpp != 32:
            return False, f"entry {w}x{h}: planes/bpp bad", []
        if doff + dsize > len(b) or b[doff:doff + 8] != b"\x89PNG\r\n\x1a\n":
            return False, f"entry {w}x{h}: data bad", []
        entries.append((w, h, b[doff:doff + dsize]))
    return True, f"{count} entries", entries


def parse_icns(b: bytes):
    if len(b) < 8 or b[:4] != b"icns":
        return False, "bad ICNS magic", []
    total = struct.unpack_from(">I", b, 4)[0]
    if total != len(b):
        return False, f"size mismatch {total}!={len(b)}", []
    off, entries = 8, []
    while off < len(b):
        if off + 8 > len(b):
            return False, "truncated entry header", []
        code = b[off:off + 4].decode("latin-1")
        ln = struct.unpack_from(">I", b, off + 4)[0]
        if ln < 8 or off + ln > len(b) or b[off + 8:off + 16] != b"\x89PNG\r\n\x1a\n":
            return False, f"{code}: entry bad", []
        entries.append((code, b[off + 8:off + ln]))
        off += ln
    return True, f"{len(entries)} entries", entries


def mean_lum(img: Image.Image) -> float:
    px = [(r + g + b) / 3 for r, g, b, a in img.convert("RGBA").getdata() if a > 128]
    return sum(px) / max(1, len(px))


# ------------------------------------------------------------------ RED

def run_red() -> int:
    log("f30 B3 verify —— mode: RED（反事实断言：故意用错误期望，要求检查器报错）")
    log(f"generated: {time.strftime('%Y-%m-%d %H:%M:%S')}  cherry: {CHERRY}")
    log()
    fails = 0

    # RED-1：断言“旧 hash 仍在”——置换后该断言必须抛 AssertionError
    try:
        rel = "build/icons/16x16.png"
        actual = sha256(CHERRY / rel)
        assert actual == OLD_H[rel], "counterfactual: old hash still present"
        log(f"[RED-1] 'old hash still there' must raise ................. FAIL (no exception!)")
        fails += 1
    except AssertionError as e:
        log(f"[RED-1] 'old hash still there' must raise ................. PASS (AssertionError: {e})")

    # RED-2：断言“tray 尺寸 = 100x100”（错误期望）——必须抛
    try:
        im = Image.open(CHERRY / "build/tray_icon.png")
        assert im.size == (100, 100), "counterfactual: wrong size expectation"
        log(f"[RED-2] wrong tray-size expectation must raise ............ FAIL (no exception!)")
        fails += 1
    except AssertionError as e:
        log(f"[RED-2] wrong tray-size expectation must raise ............ PASS (AssertionError: {e})")

    # RED-3：断言“基线文件已变化”（错误期望：事实未动）——必须抛
    try:
        rel = "build/nsis-installer.nsh"
        actual = sha256(CHERRY / rel)
        assert actual != SNAP_H[rel], "counterfactual: baseline expected to have moved"
        log(f"[RED-3] 'baseline moved' must raise ....................... FAIL (no exception!)")
        fails += 1
    except AssertionError as e:
        log(f"[RED-3] 'baseline moved' must raise ....................... PASS (AssertionError: {e})")

    log()
    log(f"RESULT: {'RED PASSED (3/3 counterfactuals raised as expected)' if fails == 0 else f'{fails} RED FAILURE(S)'}")
    return 0 if fails == 0 else 1


# ------------------------------------------------------------------ GREEN

def run_green() -> int:
    log("f30 B3 verify —— mode: GREEN（全量正向断言）")
    log(f"generated: {time.strftime('%Y-%m-%d %H:%M:%S')}  cherry: {CHERRY}")
    log()
    fails = 0

    log("== 1) hash 断言（置换目标 == new_sha256）==")
    for rel, expect in NEW_H.items():
        actual = sha256(CHERRY / rel)
        ok = actual == expect
        if not ok:
            fails += 1
        log(f"[{'PASS' if ok else 'FAIL'}] {rel} | {actual[:16]}..")
    tick("hash")

    log()
    log("== 2) 尺寸断言（重开解析）==")
    for rel, size in ICON_EXPECT.items():
        im = Image.open(CHERRY / rel)
        ok = im.size == size and im.mode == "RGBA"
        if not ok:
            fails += 1
        log(f"[{'PASS' if ok else 'FAIL'}] {rel} | {im.size} {im.mode}")
    tick("sizes")

    log()
    log("== 3) icon.ico / icon.icns 往返 ==")
    ok1, msg1, entries = parse_ico((CHERRY / "build/icon.ico").read_bytes())
    sizes = {(w, h) for w, h, _ in entries}
    expect_sizes = {(s, s) for s in (16, 24, 32, 48, 64, 128, 256)}
    ok = ok1 and sizes == expect_sizes
    decode_ok = all(Image.open(io.BytesIO(png)).size == (w, h) for w, h, png in entries) if entries else False
    log(f"[{'PASS' if ok and decode_ok else 'FAIL'}] icon.ico: {msg1} | sizes={sorted(sizes)} | per-entry decode={'OK' if decode_ok else 'BAD'}")
    if not (ok and decode_ok):
        fails += 1
    icns_ok1, icns_msg, icns_entries = parse_icns((CHERRY / "build/icon.icns").read_bytes())
    codes = [c for c, _ in icns_entries]
    expect_codes = {"icp4", "ic11", "icp5", "ic12", "icp6", "ic07", "ic13", "ic08", "ic14", "ic09", "ic10"}
    icns_decode = all(Image.open(io.BytesIO(png)).size[0] in (16, 32, 64, 128, 256, 512, 1024) for _, png in icns_entries)
    ok = icns_ok1 and set(codes) == expect_codes and icns_decode
    log(f"[{'PASS' if ok else 'FAIL'}] icon.icns: {icns_msg} | codes={sorted(codes)} | per-entry decode={'OK' if icns_decode else 'BAD'}")
    if not ok:
        fails += 1
    tick("ico/icns")

    log()
    log("== 4) tray 色彩性质 ==")
    checks = [
        ("build/tray_icon.png", "color", None),
        ("build/tray_icon_dark.png", "dark", 70),
        ("build/tray_icon_light.png", "light", 190),
    ]
    for rel, kind, thr in checks:
        im = Image.open(CHERRY / rel).convert("RGBA")
        opaque = [(r, g, b) for r, g, b, a in im.getdata() if a > 128]
        if kind == "color":
            ok = any(max(p) - min(p) > 80 and p[0] > p[2] for p in opaque) and len(opaque) > 200
            detail = f"saturated-warm px found={ok} opaque={len(opaque)}"
        else:
            ml = mean_lum(im)
            ok = (ml < thr) if kind == "dark" else (ml > thr)
            detail = f"mean luminance={ml:.1f} (thr {thr})"
        if not ok:
            fails += 1
        log(f"[{'PASS' if ok else 'FAIL'}] {rel} ({kind}) | {detail}")
    tick("tray colors")

    log()
    log("== 5) cherry 残留检查（ember 色命中）==")
    im = Image.open(CHERRY / "build/icons/1024x1024.png")
    sx = 1024 / 96.0
    px = im.getpixel((round(22 * sx), round(48 * sx)))  # 竖轴中心
    ok = max(abs(px[i] - (194, 65, 12)[i]) for i in range(3)) <= 20
    if not ok:
        fails += 1
    log(f"[{'PASS' if ok else 'FAIL'}] icons/1024 axis sample {px[:3]} ≈ #C2410C")
    t = (CHERRY / "src/renderer/src/assets/images/cherry-text-logo.svg").read_text(encoding="utf-8")
    try:
        ET.fromstring(t)
        ok = ('viewBox="32 30 421 80"' in t) and ("<text" not in t) and ("font-family" not in t) and ("Segoe" not in t)
        detail = "well-formed; tightened viewBox; font-free"
    except ET.ParseError as e:
        ok, detail = False, f"XML ParseError: {e}"
    if not ok:
        fails += 1
    log(f"[{'PASS' if ok else 'FAIL'}] cherry-text-logo.svg | {detail}")
    tick("residual")

    log()
    log("== 6) 静态核验（未动基线 == 快照）==")
    for rel in BASELINE_EXTRA:
        actual = sha256(CHERRY / rel)
        ok = actual == SNAP_H[rel]
        if not ok:
            fails += 1
        log(f"[{'PASS' if ok else 'FAIL'}] {rel} | unchanged")
    tick("baseline")

    log()
    log("== summary ==")
    log(f"targets: {len(NEW_H)}  | baselines: {len(BASELINE_EXTRA)}")
    log(f"RESULT: {'ALL PASS' if fails == 0 else f'{fails} FAILURE(S)'}")
    return 0 if fails == 0 else 1


def main() -> int:
    EVID.mkdir(exist_ok=True)
    if MODE == "red":
        code = run_red()
        out = EVID / "red_run.txt"
    else:
        code = run_green()
        out = EVID / "green_run.txt"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n[written] {out}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
