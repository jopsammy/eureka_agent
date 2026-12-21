# -*- coding: utf-8 -*-
"""f31-A batch2 pre-change snapshot: copy + SHA256 manifest (byte-level rollback)."""
import hashlib
import json
import os
import shutil
import time

ROOT = r"D:\eureka_agent"
CHERRY = os.path.join(ROOT, "cherry-studio-v1.9")
OUT = os.path.join(ROOT, "test_reports", "f31", "f31a_removal_batch2", "snapshots_20261109")

REL = [
    "src/main/index.ts",
    "src/main/ipc.ts",
    "src/preload/index.ts",
    "src/main/mcpServers/assistant.ts",
    "src/main/services/urlschema/handle-navigate.ts",
    "src/renderer/src/components/Tab/TabContainer.tsx",
    "src/renderer/src/components/Icons/SVGIcon.tsx",
    "src/renderer/src/pages/settings/DisplaySettings/SidebarIconsManager.tsx",
    "src/renderer/src/pages/home/Messages/Tools/MessageAgentTools/NavigateTool.tsx",
    "src/renderer/src/config/sidebar.ts",
    "src/renderer/src/types/index.ts",
    "src/renderer/src/i18n/label.ts",
    "src/renderer/src/store/index.ts",
    "src/renderer/src/store/migrate.ts",
    "packages/shared/IpcChannel.ts",
    "packages/shared/IpcChannel.js",
    "src/main/services/OpenClawService.ts",
    "src/main/services/__tests__/OpenClawService.test.ts",
    "src/main/services/utils/openClawParsers.ts",
    "src/renderer/src/store/openclaw.ts",
    "src/renderer/src/store/codeTools.ts",
    "src/renderer/src/hooks/useCodeTools.ts",
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main():
    os.makedirs(OUT, exist_ok=True)
    manifest = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "files": []}
    for rel in REL:
        src = os.path.join(CHERRY, rel)
        if not os.path.exists(src):
            manifest["files"].append({"rel": rel, "exists": False})
            continue
        dst = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        manifest["files"].append(
            {
                "rel": rel,
                "exists": True,
                "sha256": sha256(src),
                "bytes": os.path.getsize(src),
            }
        )
    with open(os.path.join(OUT, "SHA256_MANIFEST.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print("snapshot files:", len(manifest["files"]))
    print(json.dumps(manifest, ensure_ascii=False)[:600])


if __name__ == "__main__":
    main()
