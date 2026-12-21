import hashlib
import io
import json
import os
import shutil
import time

CFG_DIR = r"C:\Users\jopsa\.config\opencode"
CFG = os.path.join(CFG_DIR, "opencode.json")
BACKUP = os.path.join(CFG_DIR, "opencode.json.bak-20261006-r3b-explore")
OUT = r"D:\eureka_agent\test_reports\f19_live\e9r3b_sha256_presnap.json"

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()

if not os.path.exists(CFG):
    raise SystemExit("config not found: " + CFG)

before = sha256(CFG)
if os.path.exists(BACKUP):
    raise SystemExit("backup already exists, refuse to overwrite: " + BACKUP)
shutil.copy2(CFG, BACKUP)
backup_hash = sha256(BACKUP)

rec = {
    "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "config": CFG,
    "sha256_before": before,
    "backup": BACKUP,
    "sha256_backup": backup_hash,
    "backup_equal": before == backup_hash,
    "size": os.path.getsize(CFG),
}
io.open(OUT, "w", encoding="utf-8").write(json.dumps(rec, ensure_ascii=False, indent=2))
print(json.dumps(rec, ensure_ascii=False, indent=2))
