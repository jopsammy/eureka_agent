"""Independent negative/edge probe: frozen contract says illegal header names must be dropped.

This probe records actual behavior; it intentionally exits non-zero if contract-required
invariants are violated. Read-only against product code.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(r"D:\eureka_agent")
SESSION = ROOT / "modules" / "模块i_EurekaProkaryon" / "session"
MOD0 = ROOT / "modules" / "模块0_核适配层"
for p in (SESSION, MOD0):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import model_runner as mr  # noqa: E402
import u0_provider_catalog as u0cat  # noqa: E402
from provider_runner_pool import _parse_provider_specs  # noqa: E402

BAD_NAME = "X-Verify-Bad\n"


def main() -> int:
    started = time.monotonic()
    checks: list[dict] = []

    def check(name: str, ok: bool, detail=None) -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    sanitized = mr.sanitize_custom_headers({BAD_NAME: "v", "X-Ok": "ok"})
    check("model_runner_sanitize_drops_trailing_lf_name",
          BAD_NAME not in sanitized and sanitized == {"X-Ok": "ok"},
          {"sanitized_keys": list(sanitized)})

    try:
        parsed = mr._parse_contract_custom_headers({BAD_NAME: "v"}, "p")
        check("model_runner_parse_contract_drops_trailing_lf_name",
              parsed == {}, {"parsed_keys": list(parsed)})
    except Exception as exc:  # noqa: BLE001
        check("model_runner_parse_contract_drops_trailing_lf_name", False,
              {"error": f"{type(exc).__name__}: {exc}"})

    try:
        specs = _parse_provider_specs({"providers": {"p": {
            "base_url": "http://127.0.0.1:9/v1", "api_key_env": "K",
            "models": {"r": "m"}, "headers": {BAD_NAME: "v", "X-Ok": "ok"},
        }}})
        check("pool_spec_drops_trailing_lf_name",
              specs["p"].headers == {"X-Ok": "ok"},
              {"spec_headers_keys": list(specs["p"].headers)})
    except Exception as exc:  # noqa: BLE001
        check("pool_spec_drops_trailing_lf_name", False,
              {"error": f"{type(exc).__name__}: {exc}"})

    u0_cleaned = u0cat._provider_headers({"headers": {BAD_NAME: "v", "X-Ok": "ok"}}, "p")
    check("u0_provider_headers_drops_trailing_lf_name",
          u0_cleaned == {"X-Ok": "ok"},
          {"cleaned_keys": list(u0_cleaned)})
    u0_contract = u0cat.normalize_catalog({"providers": [{
        "name": "p", "base_url": "http://127.0.0.1:9/v1",
        "api_key_env": "K", "models": {"r": "m"},
        "headers": {BAD_NAME: "v", "X-Ok": "ok"},
    }]})
    u0_headers = u0_contract["providers"]["p"].get("headers", {})
    check("u0_normalize_catalog_omits_trailing_lf_name",
          u0_headers == {"X-Ok": "ok"}, {"output_headers_keys": list(u0_headers)})

    # Actual request behavior: accepted bad name leads to HTTP client failure.
    runner = mr.ModelRunner(
        api_key="k", base_url="http://127.0.0.1:9/v1", model="m",
        headers={BAD_NAME: "v", "X-Ok": "ok"})
    try:
        request = runner._build_request({"model": "m", "messages": []})
        req_headers = {k.lower(): v for k, v in request.header_items()}
        check("model_runner_request_never_contains_trailing_lf_name",
              BAD_NAME.lower() not in req_headers,
              {"request_header_keys": sorted(req_headers)})
    except Exception as exc:  # noqa: BLE001
        check("model_runner_request_never_contains_trailing_lf_name", False,
              {"error": f"{type(exc).__name__}: {exc}"})

    # Record (not fail) explicit-null observation for report GAP discussion.
    observations = {
        "explicit_headers_null_parse_contract_result":
            mr._parse_contract_custom_headers(None, "p"),
        "explicit_headers_null_u0_result":
            u0cat._provider_headers({"headers": None}, "p"),
        "regex_match_trailing_lf": bool(mr.CUSTOM_HEADER_NAME_RE.match(BAD_NAME)),
        "regex_match_trailing_cr": bool(mr.CUSTOM_HEADER_NAME_RE.match("X-Test\r")),
        "regex_match_valid": bool(mr.CUSTOM_HEADER_NAME_RE.match("X-Valid_1.2")),
    }

    result = {
        "status": "PASS" if all(c["ok"] for c in checks) else "FAIL",
        "passed": sum(1 for c in checks if c["ok"]),
        "failed": sum(1 for c in checks if not c["ok"]),
        "checks": checks,
        "observations": observations,
        "elapsed_s": round(time.monotonic() - started, 3),
    }
    (HERE / "edge_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
