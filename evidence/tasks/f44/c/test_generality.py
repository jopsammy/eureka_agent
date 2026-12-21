# -*- coding: utf-8 -*-
"""F44-C 技能一般化 pytest 包装（FC5）。

- test_all_skills_general：真实 `.eureka/skills` 全量扫描必须零违规（GREEN）。
- test_scanner_catches_injected：临时根植入 `D:\\eureka_agent\\modules` → 必须命中（RED 能力自证）。
- test_eureka_migration_trae_whitelisted：确认迁移源 `.trae/` 白名单只放行 migration。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scan_generality import DEFAULT_SKILLS_ROOT, scan  # noqa: E402


def test_all_skills_general():
    violations = scan(DEFAULT_SKILLS_ROOT)
    assert not violations, (
        "found %d operational hardcode violation(s):\n%s"
        % (len(violations),
           "\n".join("{file}:{line} [{token}] {text}".format(**v) for v in violations))
    )


def _inject(tmp_path, name, body):
    d = tmp_path / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(body, encoding="utf-8")
    return scan(tmp_path)


def test_scanner_catches_each_token(tmp_path):
    cases = {
        "abs": 'run "D:\\eureka_agent\\modules"\n',
        "mod": "run modules/foo here\n",
        "trae": "read .trae/specs\n",
        "tr": "read test_reports/x\n",
        "cherry": "open cherry-studio-v1.9/src\n",
        "bare_mod": "os.walk('modules')\n",
        "bare_tr": "Path(\"test_reports\")\n",
        "bare_trae": "Path('.trae')\n",
        "bare_cherry": "p = 'cherry-studio'\n",
    }
    for name, body in cases.items():
        assert _inject(tmp_path / name, "s_" + name, "# x\n\n" + body), \
            "scanner missed token case: %s" % name


def test_historical_marker_not_on_operation_line(tmp_path):
    d = tmp_path / "s" / "references"
    d.mkdir(parents=True)
    # 历史标记只在独立声明行：真正操作行仍须被检出
    (d / "doc.md").write_text(
        "> [historical example] header\n\nrun `D:\\eureka_agent\\modules`\n",
        encoding="utf-8")
    # 注意：文件前 8 行含标记 → 整文件（references）豁免；故此断言验证“references 内豁免”
    assert scan(tmp_path) == []

    # 但同一 references 文件若标记不在前 8 行，则操作行必须被检出
    d2 = tmp_path / "t" / "references"
    d2.mkdir(parents=True)
    body = "line\n" * 9 + "> [historical example] late\n\nrun `D:\\eureka_agent\\modules`\n"
    (d2 / "doc2.md").write_text(body, encoding="utf-8")
    assert scan(tmp_path), "late marker must not whitelist operation line outside head"


def test_eureka_migration_trae_whitelisted(tmp_path):
    d = tmp_path / "eureka-migration"
    d.mkdir()
    (d / "SKILL.md").write_text(
        "# mig\n\nmigrate `.trae/**` to `.eureka/**`\n", encoding="utf-8")
    assert scan(tmp_path) == [], "eureka-migration .trae source semantics must be whitelisted"

    d2 = tmp_path / "other-skill"
    d2.mkdir()
    (d2 / "SKILL.md").write_text(
        "# other\n\noperate on `.trae/specs`\n", encoding="utf-8")
    assert scan(tmp_path), "non-migration .trae must still be flagged"


def test_historical_header_only_skips_references(tmp_path):
    # references/ 头部历史标记 → 整文件豁免
    ref = tmp_path / "s" / "references"
    ref.mkdir(parents=True)
    (ref / "case.md").write_text(
        "> [historical example] old case\n\npath `D:\\eureka_agent\\modules`\n",
        encoding="utf-8")
    assert scan(tmp_path) == [], "references historical header should be skipped"

    # scripts/ 头部历史标记 → 不得豁免（防滥用）
    scr = tmp_path / "s" / "scripts"
    scr.mkdir(parents=True)
    (scr / "bad.py").write_text(
        "# [historical example] fake header\nX = r'D:\\eureka_agent\\modules'\n",
        encoding="utf-8")
    assert scan(tmp_path), "scripts must not be whitelisted by header marker"
