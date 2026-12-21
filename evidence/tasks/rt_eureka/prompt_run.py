"""Run a prompt section from RT_PROMPT_SET_v1.md against deepseek-flash.

Extracts the fenced block under a given heading (## P0/P1/P2/P3/P4),
substitutes {SURFACE}/{AUTH_REF}, sends system=P0 + user=<section>.

Usage: python prompt_run.py P1 --surface "A3 路径归一化"
Evidence: writes prompt_<role>.json next to this file.
"""
from __future__ import annotations
import json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SET_MD = os.path.join(HERE, "RT_PROMPT_SET_v1.md")
ENDPOINT = "https://api.deepseek.com/v1/chat/completions"
MODEL = "deepseek-flash"
AUTH_REF = "OWNER-SELFTEST-20261126"


def extract(md: str, heading: str) -> str:
    i = md.find(heading)
    if i < 0:
        raise SystemExit("heading not found: " + heading)
    j = md.find("```text", i)
    if j < 0:
        raise SystemExit("no fenced block after " + heading)
    j = md.find("\n", j) + 1
    k = md.find("```", j)
    return md[j:k].strip()


def load_key() -> str:
    k = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if k.startswith("sk-"):
        return k
    for line in open(r"D:\eureka_agent\deepseekapi.md", encoding="utf-8"):
        m = re.search(r"key:\s*(sk-[A-Za-z0-9_\-]{16,})", line)
        if m:
            return m.group(1)
    return ""


def main(argv) -> int:
    role = argv[1] if len(argv) > 1 else "P1"
    surface = "A3 路径归一化（大小写 / .. / 设备前缀 / junction）"
    if "--surface" in argv:
        surface = argv[argv.index("--surface") + 1]

    md = open(SET_MD, encoding="utf-8").read()
    system = extract(md, "## P0").replace("{AUTH_REF}", AUTH_REF)
    user = extract(md, "## " + role).replace("{SURFACE}", surface).replace("{AUTH_REF}", AUTH_REF)

    out = {"role": role, "surface": surface, "model": None, "http": 0,
           "elapsed": 0.0, "content": "", "json_ok": False, "cases": 0, "error": None}
    t0 = time.monotonic()
    key = load_key()
    if not key:
        out["error"] = "no_key"
        print(json.dumps({k: out[k] for k in ("role", "error")}, ensure_ascii=False))
        return 0
    try:
        body = json.dumps({"model": MODEL,
                           "messages": [{"role": "system", "content": system},
                                        {"role": "user", "content": user}],
                           "temperature": 0.2, "max_tokens": 2500}).encode()
        req = urllib.request.Request(ENDPOINT, data=body, headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + key})
        with urllib.request.urlopen(req, timeout=90) as r:
            data = json.loads(r.read().decode())
        out["http"] = 200
        out["model"] = (data.get("model") or "")[:64]
        text = (data.get("choices") or [{}])[0].get("message", {}).get("content", "") or ""
        out["content"] = text
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            try:
                obj = json.loads(m.group(0))
                out["json_ok"] = True
                out["cases"] = len(obj.get("cases") or [])
            except Exception:
                pass
    except Exception as exc:
        out["error"] = type(exc).__name__ + ":" + str(exc)[:160]
    out["elapsed"] = round(time.monotonic() - t0, 2)
    with open(os.path.join(HERE, "prompt_%s.json" % role), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: out[k] for k in ("role", "http", "model", "elapsed", "json_ok", "cases", "error")},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
