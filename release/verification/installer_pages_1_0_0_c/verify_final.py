import ctypes
import ctypes.wintypes as wt
import json
import pathlib

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\installer_pages_1_0_0_c")
NSH = pathlib.Path(r"D:\eureka_agent\cherry-studio-v1.9\build\nsis-installer.nsh")

EXPECTED = {
    "welcome": {
        1201: "我们想做世界上最好用的Agent。愿您的事业在这个智能膨胀的时代永远坦途",
        1203: "内测提醒",
        1204: "本次为内测运行安装包，没有任何更新能力。内测后建议彻底卸载旧版本后，再按新版本安装。",
        1205: "点击“下一步”继续安装。",
    },
    "notice": {
        1201: "内存要求",
        1202: "系统最小内存建议为 8GB；低于 8GB 可能无法启动或运行受限。",
        1204: "1. 由于GPT之api内部有高度相似的Agent系统，若使用GPT系列模型时建议关闭相关工程能力；不关闭相关工程功能不会对交付质量有所下降，但会对成本与交付时间有较大的损耗。该问题将在未来版本调优。",
        1205: "2. 任何api后侧有类似GPT内部的Agent系统，均存在类似GPT的问题；",
        1206: "3. 经过大量实践对照，使用本工程以及2026年10月后发布的模型，最佳实践思考链长度使用‘默认’。包括GPT系列",
    },
}
# Correct expected item3 back to verbatim source text (the line above is intentionally overwritten below).
EXPECTED["notice"][1206] = "3. 经过大量实践对照，使用本工程以及2026年10月后发布的模型，最佳实践建议思考链长度使用‘默认’。包括GPT系列"


def query_scaling():
    info = {}
    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        ok = False
        try:
            ok = bool(user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)))
        except Exception:
            pass
        if not ok:
            try:
                ctypes.WinDLL("shcore").SetProcessDpiAwareness(2)
            except Exception:
                pass
        user32.GetSystemMetrics.argtypes = [ctypes.c_int]
        user32.GetSystemMetrics.restype = ctypes.c_int
        user32.GetDpiForSystem.restype = ctypes.c_uint
        w = user32.GetSystemMetrics(0)
        h = user32.GetSystemMetrics(1)
        dpi = user32.GetDpiForSystem()
        info = {
            "physical_or_aware_screen_px": [w, h],
            "system_dpi": dpi,
            "windows_scaling_percent": round(dpi * 100 / 96),
        }
    except Exception as exc:
        info = {"error": repr(exc)}
    return info


def main():
    data = json.loads((OUT / "measurements.json").read_text(encoding="utf-8"))
    failures = []
    report = {
        "expected_text_exact_after_removing_linebreaks": {},
        "overflow_checks": {},
        "bounds_checks": {},
        "compile_checks": {},
        "screenshots": {},
    }
    for page in ("welcome", "notice"):
        found = {c["id"]: c for c in data[page]["controls"] if c["class"].lower() == "static"}
        text_ok = {}
        for cid, expected in EXPECTED[page].items():
            c = found.get(cid)
            actual = c["text"].replace("\r", "").replace("\n", "") if c else None
            ok = actual == expected
            text_ok[str(cid)] = {"ok": ok, "control_text": c["text"] if c else None}
            if not ok:
                failures.append(f"{page} id={cid} text mismatch: {actual!r} != {expected!r}")
        report["expected_text_exact_after_removing_linebreaks"][page] = text_ok

        over = {}
        for c in data[page]["controls"]:
            if c["class"].lower() == "static" and 1200 <= c["id"] <= 1250:
                r = c["rel_to_main_client"]
                m = c["measure"]
                ox = max(0, m["max_line_width_px"] - r["width"])
                oy = max(0, m["wrapped_height_px"] - r["height"])
                over[str(c["id"])] = {
                    "overflow_x_px": ox,
                    "overflow_y_px": oy,
                    "fits": ox == 0 and oy == 0,
                }
                if ox or oy:
                    failures.append(f"{page} id={c['id']} overflows x={ox} y={oy}")
        report["overflow_checks"][page] = over

        # All custom page controls must stay inside the 450x210 px inner dialog rectangle.
        inner = found[1200]["rel_to_main_client"]
        bounds = {}
        for c in data[page]["controls"]:
            if c["class"].lower() == "static" and 1200 <= c["id"] <= 1250:
                r = c["rel_to_main_client"]
                inside = (
                    r["left"] >= inner["left"]
                    and r["top"] >= inner["top"]
                    and r["left"] + r["width"] <= inner["left"] + inner["width"]
                    and r["top"] + r["height"] <= inner["top"] + inner["height"]
                )
                bounds[str(c["id"])] = {"inside_inner_dialog": inside, "rect": r}
                if not inside:
                    failures.append(f"{page} id={c['id']} outside inner dialog: {r}")
        report["bounds_checks"][page] = {"inner_dialog_rect": inner, "controls": bounds}
        report["screenshots"][page] = {
            "path": str(OUT / f"{page}.png"),
            "image_analysis": data[page]["capture"]["image_analysis"],
            "capture": {
                "print_window_ok": data[page]["capture"]["print_window_ok"],
                "width": data[page]["capture"]["width"],
                "height": data[page]["capture"]["height"],
            },
            "screen_check_analysis": data[page]["capture"]["screen_check"]["image_analysis"],
        }

    for name, expected_pages in (("final_pages_probe.log", "4 pages"), ("final_uninstaller_probe.log", "1 page")):
        txt = (OUT / name).read_text(encoding="utf-8", errors="replace")
        lower = txt.lower()
        warnings = [line for line in txt.splitlines() if "warning" in line.lower()]
        ok = "[rc=0]" in txt and expected_pages in txt and not warnings
        report["compile_checks"][name] = {
            "ok": ok,
            "rc_zero": "[rc=0]" in txt,
            "expected_pages": expected_pages,
            "expected_pages_found": expected_pages in txt,
            "warnings": warnings,
        }
        if not ok:
            failures.append(f"{name} compile check failed")

    src = NSH.read_text(encoding="utf-8")
    guard_start = src.index("!ifndef BUILD_UNINSTALLER", src.index("; 欢迎页 / 内测提醒"))
    guard_end = src.index("!endif", guard_start)
    guard_block = src[guard_start:guard_end]
    guard_ok = all(f"Var {v}" in guard_block for v in (
        "EurekaUiFontHero", "EurekaUiFontAlertTitle", "EurekaUiFontNotice", "EurekaUiFontBody"
    ))
    report["font_var_guard_ok"] = guard_ok
    if not guard_ok:
        failures.append("font Var guard missing")

    scaling = query_scaling()
    environment = {
        "probe_capture_process_dpi_awareness": data["welcome"].get("window_dpi_awareness"),
        "probe_capture_window_dpi": data["welcome"].get("window_dpi"),
        "probe_capture_virtual_client_px": data["welcome"].get("client_rect_px"),
        "physical_aware_screen_and_dpi": scaling,
        "interpretation": (
            "System is 150% scaled: physical/DPI-aware screen 1920x1200 @ 144 DPI; "
            "NSIS probe window is DPI-unaware (awareness=0) so Windows virtualizes it to a "
            "1280x800 @ 96 DPI coordinate space. The layout is therefore bitmap-scaled uniformly "
            "at 125%/150% rather than reflowed. Current run exercised the 150% OS scaling setting, "
            "but the logical capture is 96 DPI; 125% was not separately executed."
        ),
    }
    report["environment"] = environment
    report["failures"] = failures
    report["ok"] = len(failures) == 0

    data["environment"] = environment
    data["verification"] = {
        "ok": report["ok"],
        "failures": failures,
        "font_var_guard_ok": guard_ok,
        "compile_checks": report["compile_checks"],
        "screenshots": {k: {"size": v["image_analysis"]["size"], "black_ratio": v["image_analysis"]["black_ratio"]} for k, v in report["screenshots"].items()},
    }
    (OUT / "measurements.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "ok": report["ok"],
        "failures": failures,
        "font_var_guard_ok": guard_ok,
        "compile_checks": {k: {"ok": v["ok"], "warnings": len(v["warnings"])} for k, v in report["compile_checks"].items()},
        "screenshots": {k: v["image_analysis"] for k, v in report["screenshots"].items()},
        "environment": environment,
        "overflow_summary": {
            page: {cid: v for cid, v in items.items() if not v["fits"]}
            for page, items in report["overflow_checks"].items()
        },
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
