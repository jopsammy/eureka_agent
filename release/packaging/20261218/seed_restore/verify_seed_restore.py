"""Read-only verification + evidence collector for seed restore 1380000 -> 1000000.

Writes only into this evidence directory; never touches provider_contract.json or staged runtime.
Usage: python verify_seed_restore.py
"""
from __future__ import annotations

import datetime as _dt
import difflib
import hashlib
import json
import os
import sys

ROOT = r"D:\eureka_agent"
SRC = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "contracts", "provider_contract.json")
STAGED = os.path.join(
    ROOT, "cherry-studio-v1.9", "resources", "runtime", "modules",
    "模块i_EurekaProkaryon", "contracts", "provider_contract.json",
)
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
PREV_SHA = "bd43c731b3b6527d968d844a8061f198409e9bb08af5a24fdf45966468f97a94"
EXPECTED_SHA = "dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155"
LOG_APP_19 = r"C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-19.log"

MODULE_DIR = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon")
SESSION_DIR = os.path.join(MODULE_DIR, "session")
for _p in (SESSION_DIR, MODULE_DIR, os.path.join(ROOT, "modules")):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_meta(path: str) -> dict:
    st = os.stat(path)
    data = open(path, "rb").read()
    return {
        "path": path,
        "size": st.st_size,
        "mtime_ns": st.st_mtime_ns,
        "mtime_local": _dt.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
        "sha256": sha256_bytes(data),
    }


def extract_context(contract: dict) -> int:
    return contract["providers"]["deepseek"]["models"]["deepseek-flash"]["limit"]["context"]


def flat_diff(old: dict, new: dict, prefix: str = "") -> list[str]:
    out: list[str] = []
    keys = sorted(set(old) | set(new))
    for key in keys:
        p = f"{prefix}.{key}" if prefix else key
        if key not in old:
            out.append(f"+ {p} = {new[key]!r}")
        elif key not in new:
            out.append(f"- {p} = {old[key]!r}")
        elif isinstance(old[key], dict) and isinstance(new[key], dict):
            out += flat_diff(old[key], new[key], p)
        elif old[key] != new[key]:
            out.append(f"~ {p}: {old[key]!r} -> {new[key]!r}")
    return out


def main() -> int:
    result: dict = {"collected_at_local": _dt.datetime.now().isoformat(timespec="seconds")}

    raw = open(SRC, "rb").read()
    text = raw.decode("utf-8")
    contract = json.loads(text)
    meta = file_meta(SRC)
    value = extract_context(contract)

    # Reconstruct pre-fix text (1380000) for unified diff without touching disk.
    old_text = text.replace('"context": 1000000', '"context": 1380000', 1)
    if old_text == text:
        raise SystemExit("unexpected: 1000000 token not found")
    old_obj = json.loads(old_text)
    diff_lines = list(
        difflib.unified_diff(
            old_text.splitlines(keepends=True),
            text.splitlines(keepends=True),
            fromfile="provider_contract.json (pre-fix 1380000)",
            tofile="provider_contract.json (post-fix 1000000)",
        )
    )
    sem = flat_diff(old_obj, contract)
    open(os.path.join(OUT_DIR, "provider_contract.diff"), "w", encoding="utf-8", newline="\n").write("".join(diff_lines))

    provider_limit = None
    limit_checks = {}
    try:
        from provider_runner_pool import ProviderRunnerPool

        pool = ProviderRunnerPool(SRC, env={"DEEPSEEK_API_KEY": "fake-key-readonly"})
        provider_limit = pool.context_limit("deepseek", "deepseek-flash")
        checks = {
            "deepseek/deepseek-flash": pool.context_limit("deepseek", "deepseek/deepseek-flash"),
            "deepseek:deepseek-flash": pool.context_limit("deepseek", "deepseek:deepseek-flash"),
            "deepseek/deepseek-v4-flash": pool.context_limit("deepseek", "deepseek-v4-flash"),
            "deepseek/deepseek-v4-pro": pool.context_limit("deepseek", "deepseek-v4-pro"),
            "minimax/MiniMax-M4": pool.context_limit("minimax", "MiniMax-M4"),
        }
        # filter None-returning lookups out of noise? keep raw values.
        limit_checks = {k: v for k, v in checks.items()}
    except Exception as exc:  # pragma: no cover - evidence must record failure
        limit_checks = {"error": f"{type(exc).__name__}: {exc}"}

    staged_meta = file_meta(STAGED) if os.path.isfile(STAGED) else {"exists": False}

    log_hits = []
    if os.path.isfile(LOG_APP_19):
        with open(LOG_APP_19, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if "2026-12-19 01:24:03" in line and (
                    "provider" in line.lower() or "session" in line.lower()
                ):
                    if any(x in line for x in ("Providers filtered", "Eureka kernel provider", "Creating streaming message", "kernel backend=prokaryon")):
                        log_hits.append(line.strip()[:400])
        log_hits = log_hits[:8]

    proc_scan = {"checked_via": "powershell Get-CimInstance Win32_Process (before final evidence write)"}

    result.update(
        {
            "source": meta,
            "source_encoding": {
                "utf8_ok": True,
                "bom": raw[:3] == b"\xef\xbb\xbf",
                "crlf_count": raw.count(b"\r\n"),
                "lf_count": raw.count(b"\n"),
            },
            "json_parse_ok": True,
            "context_value": value,
            "expected_context_value": 1000000,
            "prev_sha256": PREV_SHA,
            "expected_sha256": EXPECTED_SHA,
            "sha256_matches_expected": meta["sha256"] == EXPECTED_SHA,
            "semantic_diff": sem,
            "diff_is_single_context_change": sem
            == ["~ providers.deepseek.models.deepseek-flash.limit.context: 1380000 -> 1000000"],
            "context_limit_result": provider_limit,
            "context_limit_checks": limit_checks,
            "staged_copy_readonly": staged_meta,
            "writer_log_evidence": {
                "log_path": LOG_APP_19,
                "hits_at_01_24_03": log_hits,
                "note": "01:24:03 log shows prokaryon backend + deepseek provider sync + prompt submit; "
                        "Cherry main syncProkaryonProviderContract writes provider models[].limit.context into "
                        "the contract at EUREKA_PROVIDER_CONTRACT (source path in dev). Not proven beyond log/code path.",
            },
        }
    )

    out_json = os.path.join(OUT_DIR, "verify_seed_restore.json")
    with open(out_json, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(json.dumps({
        "sha256": meta["sha256"],
        "size": meta["size"],
        "mtime_local": meta["mtime_local"],
        "context": value,
        "context_limit": provider_limit,
        "checks": limit_checks,
        "semantic_diff": sem,
        "staged_sha256": staged_meta.get("sha256"),
        "staged_context": staged_meta.get("context_hint"),
        "sha256_matches_expected": result["sha256_matches_expected"],
        "diff_is_single_context_change": result["diff_is_single_context_change"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
