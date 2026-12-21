import json, sys, hashlib, os
from pathlib import Path
import jsonschema

ROOT = Path(r"D:\eureka_agent")
PROP = ROOT / "modules" / "\u6a21\u5757i_EurekaProkaryon" / "compat" / "proposed_schemas" / "prokaryon"
PAYLOAD = ROOT / "test_reports" / "f701_eureka_prokaryon" / "run_e0c" / "V2_SUBMIT_PAYLOAD.json"
PUBLIC_TARGET = ROOT / "public" / "schema" / "prokaryon"

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()

out = {"proposed": {}, "public_pre": {}, "payload": {}}
for p in sorted(PROP.iterdir()):
    if p.is_file():
        out["proposed"][p.name] = {"bytes": p.stat().st_size, "sha256": sha256(p)}
        if p.suffix == ".json":
            try:
                json.loads(p.read_text(encoding="utf-8"))
                jsonschema.Draft7Validator.check_schema(json.loads(p.read_text(encoding="utf-8")))
                out["proposed"][p.name]["json"] = "PASS"
                out["proposed"][p.name]["draft7"] = "PASS"
            except Exception as e:
                out["proposed"][p.name]["json"] = "FAIL"
                out["proposed"][p.name]["error"] = repr(e)

out["public_pre"]["prokaryon_dir_exists"] = PUBLIC_TARGET.exists()
if PUBLIC_TARGET.exists():
    out["public_pre"]["files"] = {p.name: sha256(p) for p in PUBLIC_TARGET.iterdir() if p.is_file()}
    out["public_pre"]["count"] = len(out["public_pre"]["files"])

payload = json.loads(PAYLOAD.read_text(encoding="utf-8"))
out["payload"]["status"] = payload.get("status")
out["payload"]["count"] = len(payload.get("payloads", []))
out["payload"]["ids"] = [x.get("submission_id") for x in payload.get("payloads", [])]
out["payload"]["targets"] = [x.get("target") for x in payload.get("payloads", [])]
out["payload"]["target_matches_dir"] = all(t.startswith("public/schema/prokaryon/") for t in out["payload"]["targets"])

print(json.dumps(out, ensure_ascii=False, indent=2))
