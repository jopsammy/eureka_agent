import io

p = r"D:\eureka_agent\test_reports\f38_model_timeout_probe\verify_retry_probe.py"
s = io.open(p, encoding="utf-8").read()

pairs = [
    ('''        "no_reasoning_started": r["reasoning_started"] == 0,
    }''',
     '''        "no_reasoning_started": r["reasoning_started"] == 0,
        "probe_retry_emitted": len(r.get("stderr_model_retry") or []) >= 1,
    }'''),
    ('''        "no_text_part": r["part_text_started"] == 0 and r["part_text_single"] == 0,
    }''',
     '''        "no_text_part": r["part_text_started"] == 0 and r["part_text_single"] == 0,
        "no_retry_probe": (r.get("stderr_model_retry") or []) == [],
    }'''),
    ('''        "wall>=150": r["wall_ms"] >= 150,
    }''',
     '''        "wall>=150": r["wall_ms"] >= 150,
        "no_retry_probe": (r.get("stderr_model_retry") or []) == [],
    }'''),
    ('''        "not_failed_timeout": not (r["terminal"]["reason"] == "failed"
                                   and r["terminal"]["error_code"] == "model_timeout"),
    }''',
     '''        "not_failed_timeout": not (r["terminal"]["reason"] == "failed"
                                   and r["terminal"]["error_code"] == "model_timeout"),
        "no_retry_probe": (r.get("stderr_model_retry") or []) == [],
    }'''),
    ('''        "code=model_timeout": r["terminal"]["error_code"] == "model_timeout",
    }
    r["checks"] = checks
    r["ok"] = all(checks.values())
    return r


def _case_f2''',
     '''        "code=model_timeout": r["terminal"]["error_code"] == "model_timeout",
        "no_retry_probe": (r.get("stderr_model_retry") or []) == [],
    }
    r["checks"] = checks
    r["ok"] = all(checks.values())
    return r


def _case_f2'''),
    ('''        "total_wall_exceeds_budget": r["wall_ms"] > 2000,
    }
    r["checks"] = checks
    r["ok"] = all(checks.values())
    r["note"] = ("预算 2000ms；首次尝试 1500ms''',
     '''        "total_wall_exceeds_budget": r["wall_ms"] > 2000,
        "probe_retry_emitted": len(r.get("stderr_model_retry") or []) >= 1,
    }
    r["checks"] = checks
    r["ok"] = all(checks.values())
    r["note"] = ("预算 2000ms；首次尝试 1500ms'''),
    ('''        "wall>=1000": r["wall_ms"] >= 1000,
    }''',
     '''        "wall>=1000": r["wall_ms"] >= 1000,
        "no_retry_probe": (r.get("stderr_model_retry") or []) == [],
    }'''),
    ('''        "total_wall_exceeds_budget": r["wall_ms"] > 2000,
    }
    r["checks"] = checks
    r["ok"] = all(checks.values())
    r["note"] = ("预算 2000ms；A1 700ms''',
     '''        "total_wall_exceeds_budget": r["wall_ms"] > 2000,
        "probe_retry_emitted": len(r.get("stderr_model_retry") or []) >= 1,
    }
    r["checks"] = checks
    r["ok"] = all(checks.values())
    r["note"] = ("预算 2000ms；A1 700ms'''),
    ('''    results: dict = {"python": sys.version.split()[0], "cases": {}}
    try:''',
     '''    results: dict = {"python": sys.version.split()[0], "cases": {}}
    prev_probe = os.environ.get("EUREKA_EXEC_PROBE")
    os.environ["EUREKA_EXEC_PROBE"] = "1"
    try:'''),
    ('''    finally:
        timer.cancel()
    results["all_ok"]''',
     '''    finally:
        if prev_probe is None:
            os.environ.pop("EUREKA_EXEC_PROBE", None)
        else:
            os.environ["EUREKA_EXEC_PROBE"] = prev_probe
        timer.cancel()
    results["all_ok"]'''),
]

for old, new in pairs:
    if old not in s:
        raise SystemExit("MISSING SNIPPET:\n" + old[:120])
    s = s.replace(old, new, 1)

io.open(p, "w", encoding="utf-8").write(s)
print("patched ok")
