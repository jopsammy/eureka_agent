# -*- coding: utf-8 -*-
import json, os, struct, hashlib

CH = r"D:\eureka_agent\cherry-studio-v1.9"
WB = os.path.join(CH, "dist", "win-unpacked")
WR = os.path.join(WB, "resources")
WRT = os.path.join(WR, "runtime")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1024*1024), b""):
            h.update(c)
    return h.hexdigest()

def scan(path, needles):
    data = open(path, "rb").read()
    return {k: (v in data) for k, v in needles.items()}

needles = {
    "data-websearch-eureka-search-hint": "data-websearch-eureka-search-hint".encode("utf-8"),
    "data-websearch-eureka-search-jump": "data-websearch-eureka-search-jump".encode("utf-8"),
    "eureka-search-settings": "eureka-search-settings".encode("utf-8"),
    "chatbox_title_zh": "这里是 Chatbox（聊天窗口）的网页搜索设置".encode("utf-8"),
    "jump_zh": "前往 Eureka 搜索设置".encode("utf-8"),
    "deepseek_hint_zh": "Key 不可用时自动回退到免费搜索".encode("utf-8"),
    "syncProkaryonSearchProviderKeys": b"syncProkaryonSearchProviderKeys",
    "syncProkaryonProviderContract": b"syncProkaryonProviderContract",
    "isDeepSeekSearchProvider": b"isDeepSeekSearchProvider",
    "matchedProviderIds": b"matchedProviderIds",
    "skippedProviderIds": b"skippedProviderIds",
}
for label, p in [("out/main/index.js", os.path.join(CH, "out", "main", "index.js")),
                 ("app.asar", os.path.join(WR, "app.asar"))]:
    print(label, scan(p, needles))

# asar entries search
def asar_entries(p):
    f = open(p, "rb")
    a, bsz = struct.unpack("<II", f.read(8))
    hdr = f.read(bsz)
    payload_size, strlen = struct.unpack("<II", hdr[:8])
    d = json.loads(hdr[8:8+strlen].decode("utf-8"))
    out = []
    def walk(node, prefix=""):
        for k, v in node.get("files", {}).items():
            name = prefix + "/" + k if prefix else k
            if "files" in v:
                walk(v, name)
            else:
                out.append((name, v))
    walk(d)
    return f, 8 + bsz, out

p = os.path.join(WR, "app.asar")
f, base, entries = asar_entries(p)
print("asar_total_files", len(entries))
for name, e in entries:
    if name == "package.json":
        f.seek(base + int(e.get("offset", 0)))
        pj = json.loads(f.read(e["size"]).decode("utf-8"))
        print("asar_package", pj.get("name"), pj.get("version"))
found = {}
for name, e in entries:
    if (name.startswith("out/renderer/") and name.endswith((".js", ".json"))) or name.startswith("out/main/"):
        if int(e.get("size", 0)) > 80*1024*1024:
            continue
        f.seek(base + int(e.get("offset", 0)))
        data = f.read(e["size"])
        for k, n in needles.items():
            if n in data:
                found.setdefault(k, []).append(name)
print("asar_entry_hits", json.dumps(found, ensure_ascii=False, indent=1))

# manifest
man = json.load(open(os.path.join(WRT, "manifest.json"), encoding="utf-8"))
comps = man.get("components", {})
print("manifest_component_versions", {k: (v or {}).get("version") for k, v in comps.items()})
print("bridge_sha", (comps.get("bridge_guardian") or {}).get("sha256"))
print("tui_sha", (comps.get("tui") or {}).get("sha256"))
print("keep_exists", os.path.exists(os.path.join(WRT, "git", "tmp", "KEEP.txt")))
print("openapi_sha", sha(os.path.join(CH, "src", "main", "apiServer", "generated", "openapi-spec.json")))
print("win_files", sum(len(fn) for _, _, fn in os.walk(WB)))
