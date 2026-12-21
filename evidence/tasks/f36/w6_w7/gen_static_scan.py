"""f36 W6 static evidence generator (read-only)."""
from __future__ import annotations

import io
import re

ROOT = r"D:\eureka_agent"


def rd(rel: str) -> str:
    return io.open(f"{ROOT}/{rel}", encoding="utf-8").read()


def code_lines(body: str) -> list[str]:
    out = []
    for line in body.split("\n"):
        s = line.strip()
        if not s or s.startswith(("#", "*", "//", "/*")):
            continue
        out.append(s)
    return out


def fn_body(src: str, name: str) -> str:
    i = src.find("export function " + name)
    if i < 0:
        return ""
    j = src.find("\nexport ", i + 10)
    return src[i : j if j > 0 else len(src)]


def main() -> None:
    lines: list[str] = []
    sd = rd("start_dev.py")
    lines.append("== A-10e start_dev.py static (O-1) ==")
    lines.append('regex range\\(base, base\\+scan_limit\\) hits = %d  (expect 0)'
                 % len(re.findall(r"range\(\s*base\s*,\s*base\s*\+\s*scan_limit", sd)))
    for t in ("scan_limit", "base_fallback", "SOURCE=scan"):
        lines.append(f"{t} hits = {sd.count(t)}  (expect 0)")
    lines.append("EUREKA_KERNEL_PORT_SOURCE present = %s" % ("yes" if "EUREKA_KERNEL_PORT_SOURCE" in sd else "no"))
    i = sd.find("def resolve_live_shared_kernel_port")
    j = sd.find("def probe_shared_bridge")
    body = sd[i:j]
    import ast

    tree = ast.parse(sd)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "resolve_live_shared_kernel_port")
    doc_node = fn.body[0].value if fn.body and isinstance(fn.body[0], ast.Expr) else None
    rp_code = []
    for node in ast.walk(fn):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and "runtime_ports" in node.value:
            if node is doc_node:
                continue
            rp_code.append(node.value)
    lines.append("resolve_live_shared_kernel_port executable code references to runtime_ports = %d (expect 0)" % len(rp_code))
    lines.append("  docstring mentions runtime_ports = %s (historical note only)"
                 % ("yes" if doc_node is not None and "runtime_ports" in doc_node.value else "no"))
    lines.append("canonical single probe `_kernel_port_alive(4096)` occurrences = %d" % body.count("_kernel_port_alive(4096)"))

    ps = rd("cherry-studio-v1.9/src/main/apiServer/portSpectrum.ts")
    lines.append("")
    lines.append("== W6 TS consumers ==")
    for fn in ("resolveInstanceKernelPort", "resolveSharedKernelPort", "tryResolveSharedKernelPort", "buildRuntimePorts"):
        b = fn_body(ps, fn)
        code = code_lines(b)
        lines.append(
            "%s: calls readRuntimePorts=%s ; lease mentions=%d ; canonical/identity probe=%s"
            % (
                fn,
                any("readRuntimePorts(" in l for l in code),
                b.count("lease"),
                any("resolveCanonicalKernelPort" in l or "tryResolveSharedKernelPort" in l for l in code),
            )
        )

    lines.append("")
    lines.append("== W6 OpenCodeKernelManager.ts ==")
    okm = rd("cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts")
    lines.append("module-level KERNEL_PORT const = %s" % ("found" if re.search(r"^const KERNEL_PORT\b", okm, re.M) else "absent"))
    lines.append("resolveManagedKernelPort -> resolveInstanceKernelPort = %s"
                 % ("yes" if "return resolveInstanceKernelPort(deps)" in okm else "no"))
    lines.append("non-SI guard branches (if (isSelfIteration())) = %d" % len(re.findall(r"if \(isSelfIteration\(\)\)", okm)))
    lines.append("reloadKernelConfig defined = %s ; /config/reload refs = %d"
                 % ("yes" if "private async reloadKernelConfig" in okm else "no", okm.count("/config/reload")))
    lines.append("attach-only mentions = %d" % okm.count("attach-only"))

    lines.append("")
    lines.append("== W6 Python consumers ==")
    ad = rd("modules/模块0_核适配层/u0_kernel_adapter.py")
    i = ad.find("def candidate_kernel_ports")
    j = ad.find("async def _probe_kernel_port", i)
    b = ad[i:j]
    lines.append("u0_kernel_adapter.candidate_kernel_ports: SI range enumeration = %s (expected yes; SI unchanged)"
                 % ("yes" if "range(base, base + limit)" in b else "no"))
    si_part, _, shared_part = b.partition("elif include_canonical:")
    lines.append("shared branch (elif include_canonical) contains range() = %s (expect no)"
                 % ("yes" if "range(" in shared_part else "no"))
    lines.append("shared branch adds canonical once = %s"
                 % ("yes" if "_add(CANONICAL_KERNEL_PORT)" in shared_part else "no"))
    lines.append("shared runtime source via lease_kernel_port() in adapter = %s"
                 % ("yes" if "return lease_kernel_port()" in ad else "no"))
    bs = rd("modules/模块0_核适配层/u0_bridge_standalone.py")
    lines.append("u0_bridge_standalone.resolve_kernel_endpoint present = %s"
                 % ("yes" if "def resolve_kernel_endpoint" in bs else "no"))
    lines.append("u0_bridge_standalone delegates lease chain to adapter = %s"
                 % ("yes" if "resolve_shared_kernel_endpoint" in bs else "no"))
    hb = rd("modules/模块0_核适配层/u0_http_bridge.py")
    lines.append("u0_http_bridge kernel anchor from adapter KERNEL_BASE_URL = %s"
                 % ("yes" if 'getattr(_kernel_cfg, "KERNEL_BASE_URL"' in hb else "no"))

    io.open(f"{ROOT}/test_reports/f36/w6_w7/static_scan_w6.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
