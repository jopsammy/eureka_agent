from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
FILES = [
    ROOT / "cherry-studio-v1.9" / "src" / "main" / "services" / "agents" / "services" / "prokaryonProviderContract.ts",
    ROOT / "cherry-studio-v1.9" / "src" / "main" / "services" / "agents" / "services" / "__tests__" / "prokaryonProviderContract.test.ts",
    ROOT / "cherry-studio-v1.9" / "src" / "main" / "services" / "agents" / "services" / "__tests__" / "prokaryonProviderContract.reasoning.test.ts",
    ROOT / "cherry-studio-v1.9" / "out" / "main" / "index.js",
    ROOT / "modules" / "模块i_EurekaProkaryon" / "session" / "model_runner.py",
    ROOT / "modules" / "模块i_EurekaProkaryon" / "session" / "provider_runner_pool.py",
    ROOT / "modules" / "模块i_EurekaProkaryon" / "session" / "test_model_runner_custom_headers.py",
    ROOT / "modules" / "模块0_核适配层" / "u0_provider_catalog.py",
    ROOT / "modules" / "模块0_核适配层" / "test_u0_provider_catalog.py",
    ROOT / ".trae" / "documents" / "20261216_模块0_Eureka内核自定义请求头透传.md",
]

out = {}
for f in FILES:
    st = f.stat()
    h = hashlib.sha256(f.read_bytes()).hexdigest()
    out[str(f)] = {
        "size": st.st_size,
        "mtime": datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
        "sha256": h,
    }

Path(__file__).with_name("artifact_manifest.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=2))
