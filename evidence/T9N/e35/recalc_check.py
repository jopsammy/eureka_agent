# -*- coding: utf-8 -*-
"""E35 复算器——独立重算全部闭合判据（RECALC）。用法：python recalc_check.py"""
import io
import json
import os
import re
import sys

BASE = r"d:\eureka_agent"
SCHEMA_DIR = os.path.join(BASE, "public", "schema", "blackbox")
EV = os.path.join(BASE, "evidence", "T9N", "e35")
M10 = os.path.join(BASE, "modules", "模块10_黑盒真相感知")

R = []


def check(name, ok, detail=""):
    R.append((name, bool(ok), detail))
    print(("PASS" if ok else "FAIL"), "|", name, ("| " + str(detail)) if detail else "")


def clean(path: str) -> str:
    """证据文件归一：剥 ANSI 色码 + 折行/空白归一（终端捕获会把数字与色码交错折行）。"""
    s = io.open(path, encoding="utf-8").read()
    s = re.sub(r"\x1b\[[0-9;]*m", "", s)
    return re.sub(r"\s+", " ", s)


def main() -> int:
    reg = json.load(io.open(os.path.join(SCHEMA_DIR, "probes.registry.json"), encoding="utf-8"))
    sch = io.open(os.path.join(SCHEMA_DIR, "probes.schema.json"), encoding="utf-8").read()
    pre = json.load(io.open(os.path.join(EV, "presnap_sha256.json"), encoding="utf-8"))
    post = json.load(io.open(io.open and os.path.join(EV, "postsnap_sha256.json"), encoding="utf-8"))
    live = json.load(io.open(os.path.join(EV, "live_check.json"), encoding="utf-8"))

    # R1 契约版本三处一致（1.1.0）
    src = io.open(os.path.join(M10, "src", "shared", "probesRegistry.ts"), encoding="utf-8").read()
    check("R1 registry.version=1.1.0", reg["version"] == "1.1.0")
    check("R1 schema const 1.1.0", '"const": "1.1.0"' in sch)
    check("R1 REGISTRY_VERSION 1.1.0（模块10 投影）", "REGISTRY_VERSION = '1.1.0'" in src)

    # R2 探针清单 11 条 + 两条新探针钉死
    ids = [p["id"] for p in reg["probes"]]
    check("R2 probes=11 且含 BRG-HIST-ERRSEM/BRG-ABORT-ERRSEM", len(ids) == 11 and "BRG-HIST-ERRSEM" in ids and "BRG-ABORT-ERRSEM" in ids)
    for p in reg["probes"]:
        if p["id"].startswith("BRG-"):
            check(f"R2 {p['id']} expectStatus=[502,504] 且 verdictRules 不含 http_5xx",
                  p.get("expectStatus") == [502, 504] and "http_5xx" not in p["verdictRules"])

    # R3 add-only 终验：旧九条零新增键
    old_ids = {"N1", "N2", "N3", "N4", "N5", "N6", "N7", "KRL-HEALTH", "WCH-HEARTBEAT"}
    old_keys = {"id", "target", "kind", "endpoint", "timeoutMs", "enabledWhen", "T_idle_ms", "phase", "chainSegment", "verdictRules", "cadenceTier"}
    bad = [(p["id"], k) for p in reg["probes"] if p["id"] in old_ids for k in p if k not in old_keys]
    check("R3 旧九条探针零新增键（add-only）", not bad, bad)

    # R4 verdictRuleSet 冻结六条
    vs = {r["observation"]: r["verdict"] for r in reg["verdictRuleSet"]["rules"]}
    check("R4 冻结六条零漂移", vs == {"tcp_refused": "FAILED", "tcp_timeout": "UNKNOWN", "http_5xx": "FAILED",
                                       "probe_self_failure": "UNKNOWN", "field_missing": "UNKNOWN", "not_instrumented": "UNKNOWN"})

    # R5 runtimeParams 四键（机制承载 + E33/E34 吸收）
    rp = reg.get("runtimeParams", {})
    ok5 = (set(rp) == {"policy", "sources", "sseDiscipline", "staticLimitation"}
           and "iter_content" in rp.get("sseDiscipline", "")
           and "runtime.apiActualPort" in rp.get("sources", ""))
    check("R5 runtimeParams 四键 + E33(sseDiscipline)/E34(apiActualPort) 吸收在册", ok5)

    # R6 红先证（I8）
    red_m10 = clean(os.path.join(EV, "red_m10_e35.txt"))
    red_ch = clean(os.path.join(EV, "red_cherry_e35.txt"))
    check("R6 红：模块10 e35errsem 18 failed", "18 failed" in red_m10)
    check("R6 红：cherry executors E35 组 3 failed", "3 failed | 17 passed" in red_ch)

    # R7 绿回归（通道 A）
    g_m10 = clean(os.path.join(EV, "green_m10_full.txt"))
    g_ch = clean(os.path.join(EV, "green_cherry_blackbox.txt"))
    g_tc = clean(os.path.join(EV, "green_m10_typecheck.txt"))
    g_tcn = clean(os.path.join(EV, "green_cherry_typecheck_node.txt"))
    check("R7 绿：模块10 349/349", "349 passed (349)" in g_m10 and "1 failed" not in g_m10)
    check("R7 绿：cherry blackbox 71/71", "71 passed (71)" in g_ch)
    check("R7 typecheck 双零", "exit=0" in g_tc and "exit=0" in g_tcn)

    # R8 I7 活测（真桥无核 fail-closed 反事实）
    cks = live.get("checks", [])
    check("R8 活测 PASS：双端点 502 + pid/owner 对账 + 端口释放",
          live.get("verdict") == "PASS" and len(cks) == 2 and all(c["status"] in (502, 504) for c in cks)
          and live["i7"].get("owner_pid_match") is True and live["cleanup"].get("port_released") is True,
          [(c["probe"], c["status"]) for c in cks])

    # R9 s0601 presnap/postsnap：变更恰 3 文件
    changed = [f for f in post["files_sha256"] if post["files_sha256"][f] != pre["files"][f]["sha256"]]
    check("R9 契约变更恰 3 文件（registry/schema/CHANGELOG）", set(changed) == {"probes.registry.json", "probes.schema.json", "CHANGELOG.md"}, changed)

    # R10 export 版本串同步（cherry）
    exp = io.open(os.path.join(BASE, "cherry-studio-v1.9", "src", "main", "services", "blackbox", "export.ts"), encoding="utf-8").read()
    check("R10 export.ts 版本串 @1.1.0（E34 stale 一并修正）", "probes.schema.json @1.1.0" in exp)

    # R11 判别力反事实（200 → FAILED）在测试资产在案
    t = io.open(os.path.join(M10, "src", "collector", "__tests__", "e35errsem.test.ts"), encoding="utf-8").read()
    check("R11 判别力用例在册（200 → FAILED fail-open 形态 + 502/504 → ACTIVE）",
          "toBe('FAILED')" in t and "toBe('ACTIVE')" in t and "fail-open" in t)

    n_pass = sum(1 for _, ok, _ in R if ok)
    print(f"\nRECALC {'PASS' if n_pass == len(R) else 'FAIL'} ({n_pass}/{len(R)})")
    return 0 if n_pass == len(R) else 1


if __name__ == "__main__":
    sys.exit(main())
