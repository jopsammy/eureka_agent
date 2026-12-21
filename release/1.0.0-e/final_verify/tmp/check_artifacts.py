import hashlib
import json
import os
import re
import struct
import sys

ROOT = r"D:\eureka_agent"
CH = os.path.join(ROOT, "cherry-studio-v1.9")
DIST = os.path.join(CH, "dist")
WU = os.path.join(DIST, "win-unpacked")
RES = os.path.join(WU, "resources")
RUNTIME = os.path.join(RES, "runtime")
OUT = os.path.join(ROOT, "test_reports", "release_1_0_0_e", "final_verify")
TMP = os.path.join(OUT, "tmp")


def sha256(path, limit=None):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(4 * 1024 * 1024)
            if not b:
                break
            if limit is not None and h.tell() + len(b) > limit:
                b = b[: max(0, limit - h.tell())]
            h.update(b)
            if limit is not None and h.tell() >= limit:
                break
    return h.hexdigest()


def stream_count(path, needles):
    counts = {n: 0 for n in needles}
    with open(path, "rb") as f:
        prev = b""
        while True:
            chunk = f.read(8 * 1024 * 1024)
            if not chunk:
                break
            buf = prev + chunk
            for n in needles:
                counts[n] += buf.count(n)
            prev = buf[-64:]
    return counts


def asar_read(path):
    f = open(path, "rb")
    a, hs, hdr_size, json_len = struct.unpack("<IIII", f.read(16))
    header = json.loads(f.read(json_len).decode("utf-8"))
    base = 8 + hs
    return f, base, header


def asar_entry(f, base, header, rel):
    parts = rel.replace("\\", "/").split("/")
    node = header["files"]
    for i, p in enumerate(parts):
        node = node[p]
        if i < len(parts) - 1:
            node = node["files"]
    if "files" in node:
        return None, node
    f.seek(base + int(node["offset"]))
    return f.read(int(node["size"])), node


def main():
    res = {}
    setup = os.path.join(DIST, "Eureka-Agent-1.0.0-e-x64-setup.exe")
    st = os.stat(setup)
    res["setup"] = {
        "size": st.st_size,
        "mtime": __import__("datetime").datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
        "sha256": sha256(setup),
    }
    with open(setup, "rb") as f:
        res["setup"]["magic"] = f.read(2).decode("latin1")
    # manifest raw scan on setup exe (stream)
    res["setup"]["raw_counts"] = {k.decode("latin1"): v for k, v in stream_count(
        setup, [b"requireAdministrator", b"asInvoker", b'level="requireAdministrator"']).items()}
    res["dist_top"] = sorted(
        ({"name": e.name, "size": e.stat().st_size, "dir": e.is_dir()} for e in os.scandir(DIST)),
        key=lambda x: x["name"])
    # residue scan
    residue = []
    for dp, dn, fn in os.walk(DIST):
        for n in list(dn) + fn:
            low = n.lower()
            if n.lower().endswith(".7z") or "1.0.0-d" in low or low.endswith(".tmp"):
                residue.append(os.path.join(dp, n))
    res["dist_residue"] = residue

    # preflight
    pf = os.path.join(ROOT, "test_reports", "release_1_0_0_e", "build", "preflight_before_attempt2.txt")
    text = open(pf, "r", encoding="utf-8", errors="replace").read()
    res["preflight"] = {
        "bytes": os.path.getsize(pf),
        "lines": len(text.splitlines()),
        "pass_markers": len(re.findall(r"\[PASS\]", text)),
        "warn_markers": len(re.findall(r"\[WARN\]", text)),
        "fail_markers": len(re.findall(r"\[FAIL\]", text)),
        "summary": [l.strip() for l in text.splitlines() if "PASS=" in l][-2:],
    }

    # pack log
    pl = os.path.join(ROOT, "test_reports", "release_1_0_0_e", "build", "pack_attempt2.log")
    raw = open(pl, "rb").read()
    s = raw.decode("utf-8", "replace")
    res["pack_log"] = {
        "bytes": len(raw),
        "lines": len(s.splitlines()),
        "6000": len(re.findall(r"6000", s)),
        "6001": len(re.findall(r"6001", s)),
        "error_any_case": len(re.findall(r"error", s, re.I)),
        "exit_code_1": len(re.findall(r"Exit code[^\r\n]*\b1\b", s, re.I)),
        "exit_code_any": re.findall(r"Exit code[^\r\n]*", s, re.I)[:5],
        "warn_lines": [l for l in s.splitlines() if re.search(r"\bwarn\b", l, re.I)][:20],
        "nsis_lines": [l for l in s.splitlines() if "target=nsis" in l or "rename" in l][:5],
    }

    # manifest
    mf = os.path.join(RUNTIME, "manifest.json")
    m = json.load(open(mf, encoding="utf-8"))
    comps = m.get("components", {})
    bgc = comps.get("bridge_guardian", {})
    bgf = os.path.join(RUNTIME, "bridge_guardian.py")
    res["manifest"] = {
        "path": mf,
        "sha256": sha256(mf),
        "size": os.path.getsize(mf),
        "schemaVersion": m.get("schemaVersion"),
        "component_versions": {k: v.get("version") for k, v in comps.items()},
        "bridge_guardian": {
            "version": bgc.get("version"),
            "sha256": bgc.get("sha256"),
            "size": bgc.get("size"),
            "file_sha256": sha256(bgf),
            "file_size": os.path.getsize(bgf),
        },
        "pth": open(os.path.join(RUNTIME, "python", "python313._pth"), encoding="utf-8").read(),
        "modulesMirror_summary": {k: (m.get("modulesMirror") or {}).get(k) for k in ["mode", "moduleCount", "totalFiles", "totalBytes"]},
    }
    staged_mf = os.path.join(CH, "resources", "runtime", "manifest.json")
    if os.path.isfile(staged_mf):
        res["manifest"]["staged_sha_equal"] = sha256(staged_mf) == res["manifest"]["sha256"]
    else:
        res["manifest"]["staged_sha_equal"] = None

    # seed / tui / keep / openapi
    pcs = []
    for dp, dn, fn in os.walk(RUNTIME):
        if "provider_contract.json" in fn:
            p = os.path.join(dp, "provider_contract.json")
            d = json.load(open(p, encoding="utf-8"))
            ctx = d["providers"]["deepseek"]["models"]["deepseek-flash"]["limit"]["context"]
            pcs.append({"path": p, "sha256": sha256(p), "size": os.path.getsize(p), "context": ctx})
    res["provider_seed"] = pcs
    tui = os.path.join(RES, "eureka-tui", "eureka-tui.exe")
    res["tui"] = {"size": os.path.getsize(tui), "sha256": sha256(tui)}
    keep = os.path.join(RUNTIME, "git", "tmp", "KEEP.txt")
    res["keep"] = {"exists": os.path.isfile(keep), "size": os.path.getsize(keep) if os.path.isfile(keep) else None,
                   "sha256": sha256(keep) if os.path.isfile(keep) else None,
                   "tmp_is_dir": os.path.isdir(os.path.join(RUNTIME, "git", "tmp"))}
    oas = os.path.join(CH, "src", "main", "apiServer", "generated", "openapi-spec.json")
    res["openapi"] = {"path": oas, "sha256": sha256(oas)}
    sess = {}
    for n in ["execution.py", "model_runner.py", "provider_runner_pool.py"]:
        sp = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session", n)
        wp = os.path.join(RUNTIME, "modules", "模块i_EurekaProkaryon", "session", n)
        sess[n] = {"src_sha": sha256(sp), "win_sha": sha256(wp), "equal": sha256(sp) == sha256(wp)}
    res["session_three"] = sess

    # forbidden pollution
    pcache = pyc = pyo = tc = 0
    total = 0
    for dp, dn, fn in os.walk(WU):
        if os.path.basename(dp) == "__pycache__":
            pcache += 1
        for f in fn:
            total += 1
            if f.endswith(".pyc"):
                pyc += 1
            if f.endswith(".pyo"):
                pyo += 1
            if f.startswith("test_context_") and f.endswith(".py"):
                tc += 1
    res["win_forbidden"] = {"files": total, "pycache": pcache, "pyc": pyc, "pyo": pyo, "test_context": tc}

    # app.asar
    asar = os.path.join(RES, "app.asar")
    ast = os.stat(asar)
    res["asar"] = {"size": ast.st_size, "mtime": __import__("datetime").datetime.fromtimestamp(ast.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                   "sha256": sha256(asar)}
    f, base, header = asar_read(asar)
    try:
        pkg_raw, pkg_node = asar_entry(f, base, header, "package.json")
        pkg = json.loads(pkg_raw.decode("utf-8"))
        res["asar"]["package_json"] = {"name": pkg.get("name"), "version": pkg.get("version"), "size": pkg_node.get("size")}
        assets = header["files"]["out"]["files"]["renderer"]["files"]["assets"]["files"]
        targets = [n for n in assets if n.startswith("i18n-") or n.startswith("SettingsPage-")]
        res["asar"]["asset_targets"] = targets
        needles = {
            "attr": "data-eureka-search-provider-option",
            "zh_free": "免费搜索（OpenCode 同款 Exa / Parallel，无需 API Key）",
            "zh_deepseek": "DeepSeek 搜索（使用已配置的 DeepSeek Key）",
            "zh_label": "搜索方案",
            "zh_notsaved": "尚未保存",
            "key_providerFree": "settings.eureka.search.providerFree",
            "key_providerDeepSeek": "settings.eureka.search.providerDeepSeek",
            "key_providerLabel": "settings.eureka.search.providerLabel",
            "key_providerHint": "settings.eureka.search.providerHint",
            "key_freeHint": "settings.eureka.search.freeHint",
            "key_deepseekHint": "settings.eureka.search.deepseekHint",
            "key_keyHint": "settings.eureka.search.keyHint",
            "key_notSaved": "settings.eureka.files.notSaved",
            "key_en_free": "Free search (OpenCode-style Exa / Parallel, no API key required)",
            "key_tw_free": "免費搜尋無需 API Key（OpenCode 同款 Exa / Parallel）",
        }
        scan = {}
        for t in targets:
            raw, node = asar_entry(f, base, header, "out/renderer/assets/" + t)
            txt = raw.decode("utf-8", "replace")
            scan[t] = {k: (v in txt) for k, v in needles.items()}
            scan[t]["_size"] = node.get("size")
        res["asar"]["scan"] = scan
    finally:
        f.close()

    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
