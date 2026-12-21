# -*- coding: utf-8 -*-
"""f31 D3 方案档断言（assert_d3.py）——通道 A 单点断言 + 红先证两跑。

对象：.trae/specs/f31-architecture-audit/ledger/plan_mdlt_provider_fix.md
检查（六项，全过 = GREEN）：
  (a) 文档含 §〇~§七 各节标题；
  (b) ≥4 条假设（### H1..）且每条有 **判定**（成立/不成立/证据不足）；
  (c) 修复分档 ≥2（最小修复 + 完整修复）；
  (d) 验证判据节含可机判条目（机判条目 ≥3 + RED 反事实词）；
  (e) 禁词 0（禁词对 = 未+|归因、待+|定，本脚本按 ledger 扫描口径拼装）；
  (f) 无密钥值形态泄漏（sk- 长串 / OPENCODE_API_KEY 赋值 / apiKey JSON 长值）。

RED  = 副本删 §三 → 期望 AssertionError（判据非恒真）；
GREEN= 原件全过（含器械自检回声：各计数非空）。

用法：
  python test_reports/f31/provider/assert_d3.py green [--out <file>]
  python test_reports/f31/provider/assert_d3.py red   [--out <file>]
纪律：只读文档；只写本目录（red 夹具 + 输出日志）；无子进程；单跑秒级。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

REPO = Path(__file__).resolve().parents[3]
OUT_DIR = Path(__file__).resolve().parent
DOC = REPO / ".trae" / "specs" / "f31-architecture-audit" / "ledger" / "plan_mdlt_provider_fix.md"

# 禁词按 ledger 既有扫描口径拼装（避免在本脚本内联出禁词对全文）
BANNED_RX = re.compile("\u672a\u5f52\u56e0|\u5f85\u5b9a")

SECRET_RXS = [
    re.compile(r"(?:cs-)?sk-[A-Za-z0-9\-]{16,}"),
    re.compile(r"OPENCODE_API_KEY_[A-Z0-9_]+\s*[:=]\s*\S{8,}"),
    re.compile(r'"(?:apiKey|api_key)"\s*:\s*"(?!\{)[^"]{12,}"'),
]

SECTIONS = ["## \u00a7\u3007", "## \u00a7\u4e00", "## \u00a7\u4e8c", "## \u00a7\u4e09",
            "## \u00a7\u56db", "## \u00a7\u4e94", "## \u00a7\u516d", "## \u00a7\u4e03"]

_log_lines: list[str] = []


def log(msg: str) -> None:
    print(msg, flush=True)
    _log_lines.append(msg)


def run_checks(text: str) -> dict:
    """全量断言；任一失败即抛 AssertionError。返回观测计数（器械自检回声）。"""
    counts: dict = {}

    missing = [s for s in SECTIONS if not re.search(r"(?m)^" + re.escape(s), text)]
    assert not missing, "（a）文档缺节：%s" % missing
    counts["sections_found"] = len(SECTIONS) - len(missing)
    log("SECTIONS_FOUND=%d" % counts["sections_found"])

    hyps = re.findall(r"###\s+(H[1-9])\b", text)
    verdicts = re.findall(
        r"\*\*\u5224\u5b9a\*\*\s*\uff1a\s*\**\s*(\u4e0d\u6210\u7acb|\u6210\u7acb|\u8bc1\u636e\u4e0d\u8db3)", text)
    assert len(hyps) >= 4, "（b）假设数不足：found=%d（要求 >=4）" % len(hyps)
    assert len(verdicts) >= 4, "（b）判定条数不足：found=%d（要求 >=4）" % len(verdicts)
    assert len(verdicts) >= len(hyps), "（b）存在无判定的假设：hyps=%d verdicts=%d" % (len(hyps), len(verdicts))
    counts["hypotheses"] = len(hyps)
    counts["verdicts"] = len(verdicts)
    log("HYPOTHESES=%d" % counts["hypotheses"])
    log("VERDICTS=%d" % counts["verdicts"])

    tier_a = "\u6700\u5c0f\u4fee\u590d" in text
    tier_b = "\u5b8c\u6574\u4fee\u590d" in text
    assert tier_a and tier_b, "（c）分档不足：最小修复=%s 完整修复=%s" % (tier_a, tier_b)
    counts["tiers"] = 2
    log("TIERS=%d" % counts["tiers"])

    machine_items = text.count("\u673a\u5224\u6761\u76ee")
    assert machine_items >= 3, "（d）机判条目不足：found=%d（要求 >=3）" % machine_items
    assert "RED" in text, "（d）缺 RED 反事实设计"
    counts["machine_items"] = machine_items
    log("MACHINE_ITEMS=%d" % counts["machine_items"])

    banned_hits = len(BANNED_RX.findall(text))
    assert banned_hits == 0, "（e）禁词命中 %d 处" % banned_hits
    counts["banned_hits"] = banned_hits
    log("BANNED_HITS=%d" % counts["banned_hits"])

    secret_hits = sum(len(rx.findall(text)) for rx in SECRET_RXS)
    assert secret_hits == 0, "（f）密钥形态泄漏 %d 处" % secret_hits
    counts["secret_hits"] = secret_hits
    log("SECRET_HITS=%d" % counts["secret_hits"])

    domain_headings = len(re.findall(r"(?m)^##\s*\u57df", text))
    assert domain_headings == 0, "（g）存在「## 域」标题行 %d 处" % domain_headings
    counts["domain_headings"] = domain_headings
    log("DOMAIN_HEADINGS=%d" % counts["domain_headings"])

    return counts


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["green", "red"])
    ap.add_argument("--out", default=None)
    ap.add_argument("--doc", default=str(DOC))
    args = ap.parse_args()

    doc = Path(args.doc)
    assert doc.is_file(), "文档缺席：%s" % doc
    text = doc.read_text(encoding="utf-8")
    log("DOC=%s" % doc)
    log("DOC_SIZE=%d" % len(text))

    out = Path(args.out) if args.out else (OUT_DIR / ("green.txt" if args.mode == "green" else "red.txt"))

    if args.mode == "green":
        counts = run_checks(text)
        log("OBSERVED=" + ";".join("%s=%s" % (k, v) for k, v in counts.items()))
        log("GREEN=OK")
        rc = 0
    else:
        # RED：机械构造「删 §三」副本 → 断言必须以 AssertionError 失败（判据非恒真）
        start, end = text.find("## \u00a7\u4e09"), text.find("## \u00a7\u56db")
        assert start != -1 and end != -1 and start < end, "RED 构造失败：§三/§四 锚点缺席"
        fixture_text = text[:start] + text[end:]
        fixture = OUT_DIR / "fixture_red_section3_removed.md"
        fixture.write_text(fixture_text, encoding="utf-8")
        log("RED_FIXTURE=%s" % fixture)
        log("RED_FIXTURE_SIZE=%d" % len(fixture_text))
        raised = None
        try:
            run_checks(fixture_text)
        except AssertionError as exc:
            raised = str(exc)
        assert raised is not None, "红先证失败：删 §三 后判据仍通过（判据恒真，无区分力）"
        log("RED_EXPECTED_ASSERTION=OK")
        log("RED_MSG=%s" % raised)
        log("RED=OK")
        rc = 0

    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(_log_lines) + "\n", encoding="utf-8")
        log("WROTE=%s" % out)
    except OSError as exc:
        log("WROTE_FAIL=%s" % exc)
    return rc


if __name__ == "__main__":
    sys.exit(main())
