#!/usr/bin/env python3
"""Read-only static validation for installer notice page (no build/install)."""
import io
import json
import os
import re
import sys

NSH = r"D:\eureka_agent\cherry-studio-v1.9\build\nsis-installer.nsh"
EXPECTED_TEXTS = [
    "1. 由于GPT之api内部有高度相似的Agent系统，若使用GPT系列模型时建议关闭相关工程能力；不关闭相关工程功能不会对交付质量有所下降，但会对成本与交付时间有较大的损耗。该问题将在未来版本调优。",
    "2. 任何api后侧有类似GPT内部的Agent系统，均存在类似GPT的问题；",
    "3. 经过大量实践对照，使用本工程以及2026年10月后发布的模型，最佳实践建议思考链长度使用‘默认’。包括GPT系列",
]


def extract_block(text, start_marker, end_marker):
    start = text.find(start_marker)
    if start < 0:
        return None
    end = text.find(end_marker, start + len(start_marker))
    if end < 0:
        return None
    return text[start : end + len(end_marker)]


def main():
    raw = open(NSH, "rb").read()
    result = {"file": NSH, "bytes": len(raw), "has_bom": raw.startswith(b"\xef\xbb\xbf")}
    checks = []

    def add(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    try:
        nsh = raw.decode("utf-8")
        add("utf8_decodable", True, "strict utf-8 decode ok")
    except UnicodeDecodeError as exc:
        add("utf8_decodable", False, str(exc))
        result["checks"] = checks
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    add("no_bom_preserved", not raw.startswith(b"\xef\xbb\xbf"), "BOM absent" if not raw.startswith(b"\xef\xbb\xbf") else "BOM present")

    flat = nsh.replace("$\\r$\\n", "")
    for idx, text in enumerate(EXPECTED_TEXTS, 1):
        add(f"notice_text_{idx}_exact_after_break_removal", text in flat, text)

    macro = extract_block(nsh, "!macro customWelcomePage", "!macroend")
    add("customWelcomePage_macro_present", macro is not None or "customWelcomePage" in nsh)
    body = macro or ""
    welcome_decl = "Page custom EurekaWelcomePageCreate"
    notice_decl = "Page custom EurekaNoticePageCreate"
    page_decls = list(re.finditer(r"Page custom[^\r\n]*", body))
    decl_lines = [m.group(0).strip() for m in page_decls]
    order_ok = (
        len(decl_lines) >= 2
        and decl_lines[0] == welcome_decl
        and decl_lines[1] == notice_decl
    )
    add("page_order_welcome_then_notice", order_ok, " | ".join(decl_lines))
    between_ok = False
    if welcome_decl in body and notice_decl in body:
        w = body.index(welcome_decl) + len(welcome_decl)
        n = body.index(notice_decl, w)
        between_ok = body[w:n].strip() == ""
    add("notice_declaration_immediately_after_welcome", between_ok, "")

    func = extract_block(nsh, "Function EurekaNoticePageCreate", "FunctionEnd")
    add("notice_function_present", func is not None)
    fbody = func or ""
    add("notice_function_has_header_text", "MUI_HEADER_TEXT" in fbody and "使用说明" in fbody and "安装前请阅读" in fbody)
    add("notice_function_has_nsdialogs_create", "nsDialogs::Create 1018" in fbody)
    add("notice_function_has_error_abort_guard", bool(re.search(r"\$\{If\}\s+\$0\s+==\s+error\s*\r?\n\s*Abort", fbody)))
    add("notice_function_has_nsdialogs_show", "nsDialogs::Show" in fbody)
    add("notice_function_three_labels", fbody.count("NSD_CreateLabel") == 3, f"labels={fbody.count('NSD_CreateLabel')}")

    # lightweight static syntax sanity (not a makensis compile)
    add("macro_macroend_balance", nsh.count("!macro customWelcomePage") == 1 and nsh.count("!macroend") >= 1)
    notice_lines = [l for l in fbody.splitlines() if "NSD_CreateLabel" in l]
    add("notice_label_quote_balance", all(l.count('"') % 2 == 0 for l in notice_lines), f"label_lines={len(notice_lines)}")

    result["checks"] = checks
    result["all_ok"] = all(c["ok"] for c in checks)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
