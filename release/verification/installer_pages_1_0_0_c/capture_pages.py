import ctypes
import ctypes.wintypes as wt
import hashlib
import json
import pathlib
import subprocess
import sys
import time

from PIL import Image, ImageGrab

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\installer_pages_1_0_0_c")

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

LRESULT = ctypes.c_ssize_t
WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

user32.EnumWindows.argtypes = [WNDENUMPROC, wt.LPARAM]
user32.EnumWindows.restype = wt.BOOL
user32.EnumChildWindows.argtypes = [wt.HWND, WNDENUMPROC, wt.LPARAM]
user32.EnumChildWindows.restype = wt.BOOL
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.GetWindowThreadProcessId.restype = wt.DWORD
user32.IsWindowVisible.argtypes = [wt.HWND]
user32.IsWindowVisible.restype = wt.BOOL
user32.IsWindowEnabled.argtypes = [wt.HWND]
user32.IsWindowEnabled.restype = wt.BOOL
user32.GetWindowTextLengthW.argtypes = [wt.HWND]
user32.GetWindowTextLengthW.restype = ctypes.c_int
user32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetClassNameW.restype = ctypes.c_int
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.GetWindowRect.restype = wt.BOOL
user32.GetClientRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.GetClientRect.restype = wt.BOOL
user32.ClientToScreen.argtypes = [wt.HWND, ctypes.POINTER(wt.POINT)]
user32.ClientToScreen.restype = wt.BOOL
user32.GetDlgCtrlID.argtypes = [wt.HWND]
user32.GetDlgCtrlID.restype = ctypes.c_int
user32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
user32.GetWindowLongW.restype = ctypes.c_long
user32.SendMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.SendMessageW.restype = LRESULT
user32.SendMessageTimeoutW.argtypes = [
    wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM, wt.UINT, wt.UINT, ctypes.POINTER(ctypes.c_size_t)
]
user32.SendMessageTimeoutW.restype = LRESULT
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.PostMessageW.restype = wt.BOOL
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.ShowWindow.restype = wt.BOOL
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.SetForegroundWindow.restype = wt.BOOL
user32.GetForegroundWindow.restype = wt.HWND
user32.BringWindowToTop.argtypes = [wt.HWND]
user32.BringWindowToTop.restype = wt.BOOL
user32.RedrawWindow.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT), wt.HRGN, wt.UINT]
user32.RedrawWindow.restype = wt.BOOL
user32.UpdateWindow.argtypes = [wt.HWND]
user32.UpdateWindow.restype = wt.BOOL
user32.GetWindowDC.argtypes = [wt.HWND]
user32.GetWindowDC.restype = wt.HDC
user32.GetDC.argtypes = [wt.HWND]
user32.GetDC.restype = wt.HDC
user32.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
user32.ReleaseDC.restype = ctypes.c_int
user32.PrintWindow.argtypes = [wt.HWND, wt.HDC, wt.UINT]
user32.PrintWindow.restype = wt.BOOL
gdi32.BitBlt.argtypes = [wt.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HDC, ctypes.c_int, ctypes.c_int, wt.DWORD]
gdi32.BitBlt.restype = wt.BOOL
user32.GetDpiForWindow.argtypes = [wt.HWND]
user32.GetDpiForWindow.restype = wt.UINT
user32.GetDialogBaseUnits.restype = wt.DWORD
user32.GetSysColor.argtypes = [ctypes.c_int]
user32.GetSysColor.restype = wt.DWORD

gdi32.CreateCompatibleDC.argtypes = [wt.HDC]
gdi32.CreateCompatibleDC.restype = wt.HDC
gdi32.CreateCompatibleBitmap.argtypes = [wt.HDC, ctypes.c_int, ctypes.c_int]
gdi32.CreateCompatibleBitmap.restype = wt.HBITMAP
gdi32.SelectObject.argtypes = [wt.HDC, wt.HGDIOBJ]
gdi32.SelectObject.restype = wt.HGDIOBJ
gdi32.DeleteObject.argtypes = [wt.HGDIOBJ]
gdi32.DeleteObject.restype = wt.BOOL
gdi32.DeleteDC.argtypes = [wt.HDC]
gdi32.DeleteDC.restype = wt.BOOL
gdi32.GetDIBits.argtypes = [wt.HDC, wt.HBITMAP, wt.UINT, wt.UINT, ctypes.c_void_p, ctypes.c_void_p, wt.UINT]
gdi32.GetDIBits.restype = ctypes.c_int
gdi32.CreateCompatibleDC.restype = wt.HDC
gdi32.GetTextExtentPoint32W.argtypes = [wt.HDC, wt.LPCWSTR, ctypes.c_int, ctypes.POINTER(wt.SIZE)]
gdi32.GetTextExtentPoint32W.restype = wt.BOOL
user32.DrawTextW.argtypes = [wt.HDC, wt.LPCWSTR, ctypes.c_int, ctypes.POINTER(wt.RECT), wt.UINT]
user32.DrawTextW.restype = ctypes.c_int
gdi32.CreateFontW.argtypes = [ctypes.c_int] * 5 + [wt.DWORD] * 8 + [wt.LPCWSTR]
gdi32.CreateFontW.restype = wt.HFONT
gdi32.GetObjectW.argtypes = [wt.HGDIOBJ, ctypes.c_int, ctypes.c_void_p]
gdi32.GetObjectW.restype = ctypes.c_int
user32.GetWindowDpiAwarenessContext.argtypes = [wt.HWND]
user32.GetWindowDpiAwarenessContext.restype = ctypes.c_void_p
user32.GetAwarenessFromDpiAwarenessContext.argtypes = [ctypes.c_void_p]
user32.GetAwarenessFromDpiAwarenessContext.restype = ctypes.c_int


class LOGFONTW(ctypes.Structure):
    _fields_ = [
        ("lfHeight", wt.LONG),
        ("lfWidth", wt.LONG),
        ("lfEscapement", wt.LONG),
        ("lfOrientation", wt.LONG),
        ("lfWeight", wt.LONG),
        ("lfItalic", wt.BYTE),
        ("lfUnderline", wt.BYTE),
        ("lfStrikeOut", wt.BYTE),
        ("lfCharSet", wt.BYTE),
        ("lfOutPrecision", wt.BYTE),
        ("lfClipPrecision", wt.BYTE),
        ("lfQuality", wt.BYTE),
        ("lfPitchAndFamily", wt.BYTE),
        ("lfFaceName", wt.WCHAR * 32),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wt.DWORD),
        ("biWidth", wt.LONG),
        ("biHeight", wt.LONG),
        ("biPlanes", wt.WORD),
        ("biBitCount", wt.WORD),
        ("biCompression", wt.DWORD),
        ("biSizeImage", wt.DWORD),
        ("biXPelsPerMeter", wt.LONG),
        ("biYPelsPerMeter", wt.LONG),
        ("biClrUsed", wt.DWORD),
        ("biClrImportant", wt.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]


def get_text(hwnd):
    n = user32.GetWindowTextLengthW(hwnd)
    if n <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(n + 2)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def get_class(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 255)
    return buf.value


def post_or_send(hwnd, msg, wparam=0, lparam=0, timeout_ms=1500):
    result = ctypes.c_size_t(0)
    ok = user32.SendMessageTimeoutW(hwnd, msg, wparam, lparam, 0x0002, timeout_ms, ctypes.byref(result))
    if not ok:
        return None
    return result.value


def get_font(hwnd):
    return post_or_send(hwnd, 0x0031, 0, 0) or 0


def rect_dict(rect):
    return {"left": rect.left, "top": rect.top, "right": rect.right, "bottom": rect.bottom,
            "width": rect.right - rect.left, "height": rect.bottom - rect.top}


def window_process(hwnd):
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def find_main_window(pid, timeout_s=10.0):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        found = []

        @WNDENUMPROC
        def cb(hwnd, lparam):
            if window_process(hwnd) == pid and user32.IsWindowVisible(hwnd):
                cls = get_class(hwnd)
                text = get_text(hwnd)
                if cls == "#32770":
                    found.append((hwnd, cls, text))
            return True

        user32.EnumWindows(cb, 0)
        if found:
            return found[0][0]
        time.sleep(0.15)
    return None


def child_windows(main_hwnd):
    children = []

    @WNDENUMPROC
    def cb(hwnd, lparam):
        if user32.IsWindowVisible(hwnd):
            children.append(hwnd)
        return True

    user32.EnumChildWindows(main_hwnd, cb, 0)
    return children


def measure_text(font_handle, text, width_px):
    """Measure text using LOGFONT copied from the control's HFONT.

    GDI handles are process-local, so a font handle read from the probe process
    cannot be selected in our process. GetObjectW copies the font description;
    we recreate an equivalent local font and measure with it.
    """
    if not text or not font_handle:
        return {"max_line_width_px": 0, "wrapped_height_px": 0, "single_line_height_px": 0,
                "line_widths_px": [], "logfont": None}
    lf = LOGFONTW()
    if gdi32.GetObjectW(font_handle, ctypes.sizeof(lf), ctypes.byref(lf)) == 0:
        return {"max_line_width_px": 0, "wrapped_height_px": 0, "single_line_height_px": 0,
                "line_widths_px": [], "logfont": None, "error": "GetObjectW failed"}
    local_font = gdi32.CreateFontW(
        lf.lfHeight, lf.lfWidth, lf.lfEscapement, lf.lfOrientation, lf.lfWeight,
        lf.lfItalic, lf.lfUnderline, lf.lfStrikeOut, lf.lfCharSet,
        lf.lfOutPrecision, lf.lfClipPrecision, lf.lfQuality, lf.lfPitchAndFamily,
        lf.lfFaceName,
    )
    dc = user32.GetDC(0)
    memdc = gdi32.CreateCompatibleDC(dc)
    old = gdi32.SelectObject(memdc, local_font) if local_font else None
    try:
        norm = text.replace("\r\n", "\n").replace("\r", "\n")
        lines = norm.split("\n")
        line_widths = []
        line_heights = []
        for line in lines:
            sz = wt.SIZE()
            gdi32.GetTextExtentPoint32W(memdc, line, len(line), ctypes.byref(sz))
            line_widths.append(sz.cx)
            line_heights.append(sz.cy)
        rect = wt.RECT(0, 0, max(width_px, 1), 0)
        draw_text = norm.replace("\n", "\r\n")
        user32.DrawTextW(memdc, draw_text, len(draw_text), ctypes.byref(rect),
                        0x0400 | 0x0010 | 0x0800)  # DT_CALCRECT|DT_WORDBREAK|DT_NOPREFIX
        wrapped_h = rect.bottom - rect.top
        return {
            "max_line_width_px": max(line_widths) if line_widths else 0,
            "wrapped_height_px": wrapped_h,
            "single_line_height_px": max(line_heights) if line_heights else 0,
            "line_widths_px": line_widths,
            "logfont": {
                "lfHeight": lf.lfHeight,
                "lfWeight": lf.lfWeight,
                "lfFaceName": lf.lfFaceName,
                "lfCharSet": lf.lfCharSet,
            },
        }
    finally:
        if old:
            gdi32.SelectObject(memdc, old)
        if local_font:
            gdi32.DeleteObject(local_font)
        gdi32.DeleteDC(memdc)
        user32.ReleaseDC(0, dc)


def snapshot(hwnd):
    client = wt.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(client))
    origin = wt.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(origin))
    wrect = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(wrect))
    try:
        dpi = user32.GetDpiForWindow(hwnd)
    except Exception:
        dpi = None
    try:
        ctx = user32.GetWindowDpiAwarenessContext(hwnd)
        awareness = user32.GetAwarenessFromDpiAwarenessContext(ctx) if ctx else None
    except Exception:
        awareness = None
    base = user32.GetDialogBaseUnits()
    controls = []
    for ch in child_windows(hwnd):
        r = wt.RECT()
        user32.GetWindowRect(ch, ctypes.byref(r))
        # relative to main client origin
        rel = {
            "left": r.left - origin.x,
            "top": r.top - origin.y,
            "width": r.right - r.left,
            "height": r.bottom - r.top,
        }
        cls = get_class(ch)
        text = get_text(ch)
        cid = user32.GetDlgCtrlID(ch)
        style = user32.GetWindowLongW(ch, -16) & 0xFFFFFFFF
        font = get_font(ch)
        tm = measure_text(font, text, rel["width"])
        entry = {
            "hwnd": int(ch),
            "class": cls,
            "id": cid,
            "text": text,
            "rel_to_main_client": rel,
            "style_hex": hex(style),
            "font_handle": int(font),
            "measure": tm,
        }
        if cls.lower() == "static" or text:
            entry["overflow_x_px"] = max(0, tm["max_line_width_px"] - rel["width"])
            entry["overflow_y_px"] = max(0, tm["wrapped_height_px"] - rel["height"])
            entry["overflow"] = entry["overflow_x_px"] > 0 or entry["overflow_y_px"] > 0
        controls.append(entry)
    return {
        "window_title": get_text(hwnd),
        "window_rect_screen": rect_dict(wrect),
        "client_rect_px": {"width": client.right - client.left, "height": client.bottom - client.top},
        "client_origin_screen": {"x": origin.x, "y": origin.y},
        "window_dpi": dpi,
        "window_dpi_awareness": awareness,
        "dialog_base_units": {"raw_hex": hex(base), "base_x": base & 0xFFFF, "base_y": (base >> 16) & 0xFFFF},
        "controls": controls,
    }


def force_repaint(hwnd):
    user32.UpdateWindow(hwnd)
    user32.RedrawWindow(hwnd, None, None, 0x0001 | 0x0004 | 0x0080 | 0x0100 | 0x0400)
    for ch in child_windows(hwnd):
        user32.UpdateWindow(ch)
    time.sleep(0.35)


def grab_screen(hwnd, path):
    rect = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    img = ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom), all_screens=True)
    img.save(path)
    return {"path": str(path), "width": img.width, "height": img.height}


def capture_window(hwnd, path):
    rect = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    w = rect.right - rect.left
    h = rect.bottom - rect.top
    force_repaint(hwnd)
    screen_dc = user32.GetWindowDC(hwnd)
    mem_dc = gdi32.CreateCompatibleDC(screen_dc)
    bmp = gdi32.CreateCompatibleBitmap(screen_dc, w, h)
    old = gdi32.SelectObject(mem_dc, bmp)
    ok_print = False
    try:
        ok_print = bool(user32.PrintWindow(hwnd, mem_dc, 2))
        if not ok_print:
            ok_print = bool(user32.PrintWindow(hwnd, mem_dc, 0))
        if not ok_print:
            gdi32.BitBlt(mem_dc, 0, 0, w, h, screen_dc, 0, 0, 0x00CC0020)
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = 0
        buf = ctypes.create_string_buffer(w * h * 4)
        gdi32.GetDIBits(mem_dc, bmp, 0, h, buf, ctypes.byref(bmi), 0)
        img = Image.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRA", 0, 1).convert("RGB")
        img.save(path)
        return {"path": str(path), "width": w, "height": h, "print_window_ok": ok_print}
    finally:
        gdi32.SelectObject(mem_dc, old)
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(mem_dc)
        user32.ReleaseDC(hwnd, screen_dc)


def control_signature(snap):
    parts = []
    for c in snap["controls"]:
        rel = c["rel_to_main_client"]
        parts.append(f"{c['class']}|{c['id']}|{c['text']}|{rel['left']},{rel['top']},{rel['width']},{rel['height']}")
    return hashlib.sha256("\n".join(parts).encode("utf-8", errors="replace")).hexdigest()


def find_next_button(hwnd):
    for ch in child_windows(hwnd):
        if get_class(ch).lower() == "button":
            text = get_text(ch).replace("&", "")
            if ("下一步" in text or "Next" in text) and user32.IsWindowEnabled(ch):
                return ch
    return None


def wait_for_change(hwnd, old_sig, timeout_s=5.0):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        snap = snapshot(hwnd)
        if control_signature(snap) != old_sig:
            return snap
        time.sleep(0.15)
    return snapshot(hwnd)


def analyze_image(path):
    img = Image.open(path).convert("RGB")
    pixels = list(img.resize((max(1, img.width // 4), max(1, img.height // 4))).getdata())
    n = len(pixels)
    mean = tuple(round(sum(p[i] for p in pixels) / n, 2) for i in range(3))
    black = sum(1 for p in pixels if p[0] < 8 and p[1] < 8 and p[2] < 8)
    white = sum(1 for p in pixels if p[0] > 247 and p[1] > 247 and p[2] > 247)
    colors = len(set(pixels))
    return {
        "size": [img.width, img.height],
        "bytes": path.stat().st_size,
        "mean_rgb": mean,
        "black_ratio": round(black / n, 4),
        "white_ratio": round(white / n, 4),
        "sampled_unique_colors": colors,
        "non_black": black / n < 0.95,
    }


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "baseline"
    exe = OUT / f"{tag}_pages_probe.exe"
    if not exe.exists():
        raise SystemExit(f"missing {exe}")
    prefix = "" if tag == "final" else f"{tag}_"
    out_welcome = OUT / f"{prefix}welcome.png"
    out_notice = OUT / f"{prefix}notice.png"
    out_json = OUT / ("measurements.json" if tag == "final" else f"measurements_{tag}.json")
    started = time.monotonic()
    proc = subprocess.Popen([str(exe)], cwd=str(OUT))
    result = {"tag": tag, "exe": str(exe), "pid": proc.pid, "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    try:
        hwnd = find_main_window(proc.pid, timeout_s=10.0)
        if not hwnd:
            raise RuntimeError("main window not found")
        result["hwnd"] = int(hwnd)
        user32.ShowWindow(hwnd, 5)  # SW_SHOW
        user32.SetForegroundWindow(hwnd)
        user32.BringWindowToTop(hwnd)
        time.sleep(0.8)
        force_repaint(hwnd)
        time.sleep(0.4)

        snap1 = snapshot(hwnd)
        result["welcome"] = snap1
        result["welcome"]["page_index"] = 1
        cap1 = capture_window(hwnd, out_welcome)
        screen1 = OUT / f"welcome_screen_check_{tag}.png"
        cap1["screen_check"] = grab_screen(hwnd, screen1)
        cap1["screen_check"]["image_analysis"] = analyze_image(screen1)
        time.sleep(0.2)
        cap1["image_analysis"] = analyze_image(out_welcome)
        result["welcome"]["capture"] = cap1

        sig1 = control_signature(snap1)
        btn = find_next_button(hwnd)
        if not btn:
            result["next_button_error"] = "next button not found"
            raise RuntimeError("next button not found")
        result["next_button_text"] = get_text(btn)
        user32.PostMessageW(btn, 0x00F5, 0, 0)  # BM_CLICK
        snap2 = wait_for_change(hwnd, sig1, timeout_s=6.0)
        if control_signature(snap2) == sig1:
            # retry with WM_COMMAND IDOK to parent dialog
            user32.PostMessageW(hwnd, 0x0111, 1, 0)
            snap2 = wait_for_change(hwnd, sig1, timeout_s=6.0)
        if control_signature(snap2) == sig1:
            result["notice_error"] = "page did not change after clicking next"
            raise RuntimeError("page did not change after clicking next")
        time.sleep(0.5)
        force_repaint(hwnd)
        time.sleep(0.4)
        snap2 = snapshot(hwnd)
        result["notice"] = snap2
        result["notice"]["page_index"] = 2
        cap2 = capture_window(hwnd, out_notice)
        screen2 = OUT / f"notice_screen_check_{tag}.png"
        cap2["screen_check"] = grab_screen(hwnd, screen2)
        cap2["screen_check"]["image_analysis"] = analyze_image(screen2)
        time.sleep(0.2)
        cap2["image_analysis"] = analyze_image(out_notice)
        result["notice"]["capture"] = cap2
        result["elapsed_s"] = round(time.monotonic() - started, 3)
    finally:
        # terminate only the process spawned by this script
        try:
            proc.terminate()
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
                proc.wait(timeout=3)
            except Exception:
                pass
    out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {out_welcome} ({out_welcome.stat().st_size if out_welcome.exists() else 'missing'})")
    print(f"wrote {out_notice} ({out_notice.stat().st_size if out_notice.exists() else 'missing'})")
    print(f"wrote {out_json}")
    for page in ("welcome", "notice"):
        if page in result:
            p = result[page]
            cap = p["capture"]["image_analysis"]
            print(f"{page}: title={p['window_title']!r} client={p['client_rect_px']} dpi={p['window_dpi']} "
                  f"awareness={p['window_dpi_awareness']} "
                  f"image={cap['size']} black_ratio={cap['black_ratio']} white_ratio={cap['white_ratio']} "
                  f"print_ok={p['capture']['print_window_ok']}")
            for c in p["controls"]:
                if c["class"].lower() == "static":
                    r = c["rel_to_main_client"]
                    m = c["measure"]
                    print(f"  static id={c['id']} rel=({r['left']},{r['top']},{r['width']}x{r['height']}) "
                          f"text_w={m['max_line_width_px']} wrapped_h={m['wrapped_height_px']} "
                          f"overflow=({c['overflow_x_px']},{c['overflow_y_px']}) text={c['text'][:55]!r}")


if __name__ == "__main__":
    main()
