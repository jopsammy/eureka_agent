import base64
import hashlib
import json
import time
import urllib.request
from pathlib import Path

OUT = Path(r"D:\eureka_agent\test_reports\packaging_prep_20261218\toolchain")
DL = OUT / "nsis_downloads_check"
DL.mkdir(parents=True, exist_ok=True)

ITEMS = [
    {
        "key": "nsis",
        "url": "https://github.com/electron-userland/electron-builder-binaries/releases/download/nsis-3.0.4.1/nsis-3.0.4.1.7z",
        "file": "nsis-3.0.4.1.7z",
        "sha512_b64": "VKMiizYdmNdJOWpRGz4trl4lD++BvYP2irAXpMilheUP0pc93iKlWAoP843Vlraj8YG19CVn0j+dCo/hURz9+Q==",
    },
    {
        "key": "nsis-resources",
        "url": "https://github.com/electron-userland/electron-builder-binaries/releases/download/nsis-resources-3.4.1/nsis-resources-3.4.1.7z",
        "file": "nsis-resources-3.4.1.7z",
        "sha512_b64": "Dqd6g+2buwwvoG1Vyf6BHR1b+25QMmPcwZx40atOT57gH27rkjOei1L0JTldxZu4NFoEmW4kJgZ3DlSWVON3+Q==",
    },
]

results = []
for item in ITEMS:
    rec = {"key": item["key"], "url": item["url"], "expected_sha512_b64": item["sha512_b64"]}
    t0 = time.time()
    try:
        req = urllib.request.Request(item["url"], headers={"User-Agent": "eureka-packaging-prep/1.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            rec["http_status"] = resp.status
            data = resp.read()
        rec["bytes"] = len(data)
        dest = DL / item["file"]
        dest.write_bytes(data)
        rec["saved"] = str(dest)
        h = hashlib.sha512(data).digest()
        actual_b64 = base64.b64encode(h).decode("ascii")
        rec["actual_sha512_b64"] = actual_b64
        rec["sha512_match"] = actual_b64 == item["sha512_b64"]
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {e}"
    rec["elapsed_s"] = round(time.time() - t0, 2)
    results.append(rec)
    print(json.dumps(rec, ensure_ascii=False))

(OUT / "nsis_checksum_verify.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
