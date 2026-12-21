import hashlib
import json
import os
import struct
import sys

CH = r"D:\eureka_agent\cherry-studio-v1.9"
REPO = r"D:\eureka_agent"
WIN = os.path.join(CH, "dist", "win-unpacked")
RT = os.path.join(WIN, "resources", "runtime")
ASAR = os.path.join(WIN, "resources", "app.asar")
OUT = r"D:\eureka_agent\test_reports\release_1_0_0_f\final_verify"


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def info(p):
    if not os.path.exists(p):
        return {"exists": False, "path": p}
    st = os.stat(p)
    return {"exists": True, "path": p, "size": st.st_size, "sha256": sha256_file(p)}


res = {}

# provider contract seed(s)
pcs = []
for dp, dn, fn in os.walk(RT):
    if "provider_contract.json" in fn:
        fp = os.path.join(dp, "provider_contract.json")
        with open(fp, encoding="utf-8") as f:
            d = json.load(f)
        ctx = (d.get("providers", {}).get("deepseek", {}).get("models", {})
               .get("deepseek-flash", {}).get("limit", {}).get("context"))
        pcs.append({"path": fp, "size": os.path.getsize(fp), "sha256": sha256_file(fp),
                    "deepseek_flash_context": ctx})
res["provider_contracts"] = pcs
res["provider_seed_ok"] = (len(pcs) == 1
                           and pcs[0]["sha256"] == "dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155"
                           and pcs[0]["deepseek_flash_context"] == 1000000)

res["keep_txt"] = info(os.path.join(RT, "git", "tmp", "KEEP.txt"))
res["git_tmp_isdir"] = os.path.isdir(os.path.join(RT, "git", "tmp"))

sess = {}
for name in ["execution.py", "model_runner.py", "provider_runner_pool.py"]:
    src = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session", name)
    winp = os.path.join(RT, "modules", "模块i_EurekaProkaryon", "session", name)
    si, wi = info(src), info(winp)
    sess[name] = {"source": si, "win": wi,
                  "equal": si.get("sha256") == wi.get("sha256") and si.get("exists")}
res["session_three_files"] = sess

res["openapi_spec"] = info(os.path.join(CH, "src", "main", "apiServer", "generated", "openapi-spec.json"))
res["openapi_unchanged"] = res["openapi_spec"].get("sha256") == "4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef"

res["tui"] = info(os.path.join(WIN, "resources", "eureka-tui", "eureka-tui.exe"))
res["bridge_guardian"] = info(os.path.join(RT, "bridge_guardian.py"))
res["pth"] = open(os.path.join(RT, "python", "python313._pth"), encoding="utf-8").read().splitlines()

# ---- independent asar parse ----
MAIN_NEEDLES = ["syncProkaryonSearchProviderKeys", "isDeepSeekSearchProvider", "matchedProviderIds"]
RENDER_NEEDLES = [
    "data-websearch-eureka-search-hint",
    "data-websearch-eureka-search-jump",
    "eureka-search-settings",
    "这里是 Chatbox（聊天窗口）的网页搜索设置",
    "前往 Eureka 搜索设置",
    "Key 不可用时自动回退到免费搜索",
]
with open(ASAR, "rb") as f:
    first8 = f.read(8)
    a, header_pickle_size = struct.unpack("<II", first8)
    assert a == 4, a
    hdr = f.read(header_pickle_size)
    payload_size, strlen = struct.unpack("<II", hdr[:8])
    header = json.loads(hdr[8:8 + strlen].decode("utf-8"))
    data_base = 8 + header_pickle_size

    entries = []

    def walk(node, prefix=""):
        for k, v in node.get("files", {}).items():
            name = prefix + "/" + k if prefix else k
            if "files" in v:
                walk(v, name)
            else:
                entries.append((name, v))

    walk(header)

    def read_entry(e):
        f.seek(data_base + int(e["offset"]))
        return f.read(int(e["size"]))

    def scan(needles):
        hits = {n: [] for n in needles}
        for name, e in entries:
            if "offset" not in e or "size" not in e:
                continue
            sz = int(e["size"])
            if sz > 200 * 1024 * 1024:
                continue
            data = read_entry(e)
            for n in needles:
                if n.encode("utf-8") in data:
                    hits[n].append({"entry": name, "size": sz, "unpacked": bool(e.get("unpacked"))})
        return hits

    pj_entry = header.get("files", {}).get("package.json")
    pj = json.loads(read_entry(pj_entry).decode("utf-8")) if pj_entry and "offset" in pj_entry else None
    res["asar"] = {
        "size": os.path.getsize(ASAR),
        "sha256": sha256_file(ASAR),
        "header_pickle_size": header_pickle_size,
        "entries_total": len(entries),
        "package_version": (pj or {}).get("version"),
        "package_name": (pj or {}).get("name"),
        "main_needles": scan(MAIN_NEEDLES),
        "renderer_locale_needles": scan(RENDER_NEEDLES),
    }
    key_entries = {}
    for name, e in entries:
        if name in ("out/main/index.js", "package.json") or (
            name.startswith("out/renderer/assets/") and (
                name.endswith(".js") or name.endswith(".json")) and any(
                x in name for x in ("SettingsPage", "i18n-", "zh-cn", "zh_CN", "en-US", "ru-RU", "en-us", "ru-ru"))
        ):
            data = read_entry(e)
            key_entries[name] = {"size": int(e["size"]), "sha256": hashlib.sha256(data).hexdigest()}
    res["asar_key_entries"] = key_entries
    res["asar_entries_sample"] = [n for n, _ in entries if n.startswith("out/renderer/assets/") and ("i18n" in n or "SettingsPage" in n)][:20]

with open(os.path.join(OUT, "asar_runtime_check.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
