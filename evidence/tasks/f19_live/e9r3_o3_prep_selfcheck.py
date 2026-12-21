# E9R3 O3: 器械自检 —— 临时 XDG_CONFIG_HOME 是否真实改变全局配置读取 + 全局配置零触碰
import hashlib
import json
import os
import shutil
import subprocess

BIN = r"D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe"
PROJ = r"D:\eureka_agent"
LIVE = r"D:\eureka_agent\test_reports\f19_live"
TMPCFG = os.path.join(LIVE, "e9r3_o3_tmpcfg")
GLOBALCFG = os.path.expanduser(r"~\.config\opencode\opencode.json")
BACKUP = os.path.expanduser(r"~\.config\opencode\opencode.json.bak-20261006-r3-todowrite")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest().upper()


os.makedirs(os.path.join(TMPCFG, "opencode"), exist_ok=True)
tmp_cfg_path = os.path.join(TMPCFG, "opencode", "opencode.json")
shutil.copyfile(BACKUP, tmp_cfg_path)

env_temp = dict(os.environ)
env_temp["XDG_CONFIG_HOME"] = TMPCFG

global_sha_before = sha(GLOBALCFG)

r1 = subprocess.run([BIN, "debug", "config"], cwd=PROJ, capture_output=True, timeout=120)
open(os.path.join(LIVE, "e9r3_o3_debug_global.out.txt"), "wb").write(r1.stdout)
open(os.path.join(LIVE, "e9r3_o3_debug_global.err.txt"), "wb").write(r1.stderr)

r2 = subprocess.run([BIN, "debug", "config"], cwd=PROJ, env=env_temp, capture_output=True, timeout=120)
open(os.path.join(LIVE, "e9r3_o3_debug_temp.out.txt"), "wb").write(r2.stdout)
open(os.path.join(LIVE, "e9r3_o3_debug_temp.err.txt"), "wb").write(r2.stderr)

global_sha_after = sha(GLOBALCFG)


def tidbits(raw):
    try:
        parsed = json.loads(raw.decode("utf-8", errors="replace"))
    except Exception as exc:
        return {"parse_error": str(exc)}
    out = {}
    agents = parsed.get("agent") or {}
    for name in ("general", "explore"):
        perm = ((agents.get(name) or {}).get("permission")) or {}
        out[name] = {
            "has_todowrite": "todowrite" in perm,
            "todowrite": perm.get("todowrite"),
        }
    return out


summary = {
    "backup_path": BACKUP,
    "backup_sha256": sha(BACKUP),
    "tmp_cfg_sha256": sha(tmp_cfg_path),
    "global_sha_before": global_sha_before,
    "global_sha_after": global_sha_after,
    "global_untouched": global_sha_before == global_sha_after,
    "rc_global": r1.returncode,
    "rc_temp": r2.returncode,
    "global_agents": tidbits(r1.stdout),
    "temp_agents": tidbits(r2.stdout),
}
with open(os.path.join(LIVE, "e9r3_o3_selfcheck.json"), "w", encoding="utf-8") as fh:
    fh.write(json.dumps(summary, ensure_ascii=False, indent=2))
print(json.dumps(summary, ensure_ascii=False, indent=2))
