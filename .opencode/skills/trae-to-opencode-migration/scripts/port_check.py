#!/usr/bin/env python3
r"""port_check.py — trae→opencode skill 转换校验器（只验不改）。

用法:
    python port_check.py --selftest              # 器械自检（红绿双跑，临时夹具，先自检后扫描）
    python port_check.py scan <skill_dir>        # 残留扫描 + frontmatter 校验（递归）
    python port_check.py pair <src_dir> <dst_dir># 差异对照报告（trae 源 → opencode 副本）
可选:
    --json     机器可读输出
    --strict   pair 模式下把 review hunk 视为失败（复验用）
退出码:
    0 = 绿 / 1 = 红（命中或对齐缺失）/ 2 = 用法错误

边界: 本脚本无任何写路径（selftest 仅写系统临时目录）；不得用于自动改写文件。
豁免: 路径中出现 trae-to-opencode-migration 目录名时，该文件豁免 token/语义扫描
      （转换 Skill 自身文档按职责保留源侧 token 名作映射说明），豁免在输出中显式报告。
误报裁决: 行内注记 `port-check-waive: <理由>` 将该行硬类命中降级为 waived（不阻断，
          但须在留痕文档登记；输出逐条列出，不静默）。判据口径: launch( 硬判仅捕
          **裸调用**（(?<![\w.])launch），x.launch( 等库方法调用不判（2026-10-05 第二轮校准）。
"""

import difflib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TRAE_TOKENS = (
    "AskUserQuestion",
    "TodoWrite",
    "SearchCodebase",
    "NotifyUser",
    "parallel-sub-agent",
    "general_purpose_task",
)

SEMANTIC_HARD = (
    (re.compile(r"(?<![\w.])launch\s*\("), "裸 launch( 调用——应为 task(（库方法调用 x.launch( 不判）"),
    (re.compile(r"response_language\s*[=:]"), "response_language 参数赋值——应写进 prompt"),
    (re.compile(r"subagent_type\s*=\s*[\"']?search"), "subagent_type=search——opencode 禁止"),
    (re.compile(r"TRAE\s*特化命令"), "「TRAE 特化命令」标题——应改「工具约定」"),
)

NEGATION_RX = re.compile(r"(禁止|严禁|不允许|不得|无此|不存在|已弃用|deprecated)")
WAIVE_RX = re.compile(r"port-check-waive", re.IGNORECASE)

SEMANTIC_SOFT = (
    (re.compile(r"\bresume\b"), "resume——检查是否旧续接机制残留"),
    (re.compile(r'"query"\s*:'), '"query":——检查是否 task 参数（应为 prompt；websearch 的 query 除外）'),
    (re.compile(r"response_language(?!\s*[=:])"), "response_language 字样——确认仅为说明性提及（赋值用法为硬命中）"),
    (re.compile(r"\bTRAE\b"), "TRAE 字样——检查是否平台特化表述"),
    (re.compile(r"\bClaude\b"), "Claude 字样——检查是否 Claude 系工具名断言（迁移批观察项）"),
)

MARKER_SRC = re.compile(
    r"(AskUserQuestion|TodoWrite|SearchCodebase|NotifyUser|parallel-sub-agent"
    r"|general_purpose_task|(?<![\w.])launch\s*\(|response_language|TRAE\s*特化命令|Task（Subagent）)"
)
MARKER_DST = re.compile(
    r"(todowrite|notify_user|`question`|question\s*\(|subagent_type\s*=\s*[\"']general[\"']"
    r"|工具约定|task\s*\(|\b(read|grep|glob|write|edit|bash|webfetch|websearch|skill)\b)"
)

NORM_SRC = (
    (re.compile(r"AskUserQuestion|TodoWrite|SearchCodebase|NotifyUser|parallel-sub-agent|general_purpose_task"),
     "@T@"),
    (re.compile(r"TRAE\s*特化命令"), "@T@"),
    (re.compile(r"(?<![\w.])launch\s*\("), "@T@("),
    (re.compile(r"response_language"), "@T@"),
    (re.compile(r"\b(Read|Grep|Glob|Write|Edit|Bash|WebFetch|WebSearch|Skill)\b"), "@T@"),
)
NORM_DST = (
    (re.compile(r"`question`|question\s*\("), "@T@("),
    (re.compile(r"todowrite|notify_user"), "@T@"),
    (re.compile(r"opencode\s*工具约定"), "@T@"),
    (re.compile(r"subagent_type\s*=\s*[\"']general[\"']|`general`"), "@T@"),
    (re.compile(r"task\s*\("), "@T@("),
    (re.compile(r"\b(read|grep|glob|write|edit|bash|webfetch|websearch|skill)\b"), "@T@"),
)


def normalize(line: str, norms) -> str:
    out = line
    for rx, rep in norms:
        out = rx.sub(rep, out)
    return out.strip()

TEXT_EXT = {
    ".md", ".py", ".json", ".txt", ".html", ".yml", ".yaml", ".ts", ".tsx",
    ".js", ".jsx", ".mjs", ".cjs", ".toml", ".css", ".sh", ".ps1", ".bat",
}
SKIP_DIR_NAMES = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".idea", ".vscode"}
EXEMPT_DIR_NAME = "trae-to-opencode-migration"
ALLOWED_KEYS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def read_text(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig", errors="replace")


def iter_text_files(root: Path):
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in TEXT_EXT:
            continue
        if any(part in SKIP_DIR_NAMES for part in p.parts):
            continue
        yield p


def is_exempt(p: Path) -> bool:
    return EXEMPT_DIR_NAME in p.parts


def finding(kind: str, detail: str, rel: str, line: int = None, text: str = None) -> dict:
    out = {"kind": kind, "detail": detail, "file": rel}
    if line is not None:
        out["line"] = line
    if text is not None:
        out["text"] = text.strip()[:200]
    return out


def check_frontmatter(skill_md: Path):
    hard, soft = [], []
    rel = skill_md.name
    try:
        text = read_text(skill_md)
    except OSError as e:
        return [f"读取失败: {e}"], []
    if not text.startswith("---"):
        return ["缺少 frontmatter（文件未以 --- 开头）"], []
    m = re.match(r"^---[ \t]*\n(.*?)\n---[ \t]*(\n|$)", text, re.DOTALL)
    if not m:
        return ["frontmatter 分隔符不完整"], []
    raw = m.group(1)
    data = None
    if yaml is not None:
        try:
            data = yaml.safe_load(raw)
        except yaml.YAMLError as e:
            return [f"YAML 解析失败: {e}"], []
        if not isinstance(data, dict):
            return ["frontmatter 不是 YAML 字典"], []
    else:
        soft.append("PyYAML 不可用：降级为简化解析（长 description / 复杂结构可能失真）")
        data = {}
        for key in ("name", "description"):
            mm = re.search(rf"^{key}\s*:\s*(.+)$", raw, re.MULTILINE)
            if mm:
                data[key] = mm.group(1).strip().strip('"').strip("'")
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        hard.append("缺少或非法 name")
    else:
        name = name.strip()
        if not NAME_RE.match(name):
            hard.append(f"name 不合规（应为小写 kebab-case）: {name!r}")
        if skill_md.parent.name != name:
            hard.append(f"name ({name!r}) != 目录名 ({skill_md.parent.name!r})")
        if len(name) > 64:
            hard.append(f"name 超长（{len(name)} > 64）")
    desc = data.get("description")
    if not isinstance(desc, str) or not desc.strip():
        hard.append("缺少或非法 description")
    else:
        d = desc.strip()
        if len(d) > 1024:
            hard.append(f"description 超长（{len(d)} > 1024）")
        if "<" in d or ">" in d:
            hard.append("description 含尖括号 <>")
    extra = set(data.keys()) - ALLOWED_KEYS
    if extra:
        soft.append(f"frontmatter 存在非标准键: {', '.join(sorted(extra))} (file={rel})")
    return hard, soft


def scan_tree(root: Path) -> dict:
    hard, soft, waived, exempted = [], [], [], []
    exempted_hits = 0
    files_scanned = 0
    frontmatter = []
    for p in iter_text_files(root):
        rel = str(p.relative_to(root))
        if is_exempt(p):
            exempted.append(rel)
            for line in read_text(p).splitlines():
                if any(tok in line for tok in TRAE_TOKENS):
                    exempted_hits += 1
                for rx, msg in SEMANTIC_HARD:
                    if rx.search(line):
                        exempted_hits += 1
            continue
        files_scanned += 1
        text = read_text(p)
        for ln, line in enumerate(text.splitlines(), 1):
            line_waived = bool(WAIVE_RX.search(line))
            for tok in TRAE_TOKENS:
                if tok in line:
                    if line_waived:
                        waived.append(finding("waived", f"{tok}（已裁误报豁免）", rel, ln, line))
                    else:
                        hard.append(finding("token", tok, rel, ln, line))
            for rx, msg in SEMANTIC_HARD:
                if rx.search(line):
                    if line_waived:
                        waived.append(finding("waived", msg + "（已裁误报豁免）", rel, ln, line))
                    elif NEGATION_RX.search(line):
                        soft.append(finding("soft", msg + "（说明性提及，降级）", rel, ln, line))
                    else:
                        hard.append(finding("semantic", msg, rel, ln, line))
            for rx, msg in SEMANTIC_SOFT:
                if rx.search(line):
                    soft.append(finding("soft", msg, rel, ln, line))
    for p in sorted(root.rglob("SKILL.md")):
        if not p.is_file() or any(part in SKIP_DIR_NAMES for part in p.parts):
            continue
        h, s = check_frontmatter(p)
        rel = str(p.relative_to(root))
        for issue in h:
            hard.append(finding("frontmatter", issue, rel))
        for issue in s:
            soft.append(finding("soft", issue, rel))
        frontmatter.append({"file": rel, "ok": not h, "issues": h})
    return {
        "command": "scan",
        "root": str(root),
        "result": "RED" if hard else "GREEN",
        "hard": hard,
        "soft": soft,
        "waived": waived,
        "frontmatter": frontmatter,
        "exempted_files": exempted,
        "exempted_hits": exempted_hits,
        "files_scanned": files_scanned,
        "skill_md_count": len(frontmatter),
    }


def build_file_map(root: Path) -> dict:
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and not any(part in SKIP_DIR_NAMES for part in p.parts):
            out[str(p.relative_to(root)).replace("\\", "/")] = p
    return out


def classify_line_pair(a, b):
    if normalize(a, NORM_SRC) == normalize(b, NORM_DST):
        return True
    if MARKER_SRC.search(a) and MARKER_DST.search(b):
        return difflib.SequenceMatcher(None, a, b).ratio() >= 0.5
    return False


def classify_changed(removed, added):
    pairs = list(zip(removed, added))
    flags = [classify_line_pair(a, b) for a, b in pairs]
    flags += [bool(MARKER_SRC.search(t)) for t in removed[len(pairs):]]
    flags += [bool(MARKER_DST.search(t)) for t in added[len(pairs):]]
    if not flags:
        return "review"
    if all(flags):
        return "expected-ish"
    if not any(flags):
        return "review"
    return "mixed"


def diff_hunks(src_lines, dst_lines):
    hunks = []
    sm = difflib.SequenceMatcher(a=src_lines, b=dst_lines, autojunk=False)
    for group in sm.get_grouped_opcodes(2):
        removed, added = [], []
        for tag, i1, i2, j1, j2 in group:
            if tag in ("replace", "delete"):
                removed.extend(src_lines[i1:i2])
            if tag in ("replace", "insert"):
                added.extend(dst_lines[j1:j2])
        if not removed and not added:
            continue
        kind = classify_changed(removed, added)
        hunks.append({
            "kind": kind,
            "src_start": group[0][1] + 1,
            "dst_start": group[0][3] + 1,
            "removed": removed,
            "added": added,
        })
    return hunks


def pair_trees(src: Path, dst: Path) -> dict:
    src_files, dst_files = build_file_map(src), build_file_map(dst)
    missing = sorted(set(src_files) - set(dst_files))
    extra = sorted(set(dst_files) - set(src_files))
    files = []
    for rel in sorted(set(src_files) & set(dst_files)):
        s, d = src_files[rel], dst_files[rel]
        if s.suffix.lower() not in TEXT_EXT or d.suffix.lower() not in TEXT_EXT:
            if s.read_bytes() != d.read_bytes():
                files.append({"rel": rel, "status": "binary-differs", "hunks": []})
            continue
        s_lines, d_lines = read_text(s).splitlines(), read_text(d).splitlines()
        if s_lines == d_lines:
            continue
        hunks = diff_hunks(s_lines, d_lines)
        files.append({"rel": rel, "status": "modified", "hunks": hunks})
    review_count = sum(1 for f in files for h in f["hunks"] if h["kind"] == "review")
    return {
        "command": "pair",
        "src": str(src),
        "dst": str(dst),
        "missing_in_target": missing,
        "extra_in_target": extra,
        "files": files,
        "review_hunks": review_count,
        "expected_hunks": sum(1 for f in files for h in f["hunks"] if h["kind"] == "expected-ish"),
    }


def print_scan(res: dict):
    print(f"== scan: {res['root']} ==")
    for f in res["hard"]:
        loc = f"{f['file']}:{f.get('line', '-')}"
        print(f"[FAIL][{f['kind']}] {f['detail']} @ {loc} | {f.get('text', '')}")
    for f in res["soft"]:
        loc = f"{f['file']}:{f.get('line', '-')}"
        print(f"[SOFT] {f['detail']} @ {loc} | {f.get('text', '')}")
    for f in res["waived"]:
        loc = f"{f['file']}:{f.get('line', '-')}"
        print(f"[WAIVED] {f['detail']} @ {loc} | {f.get('text', '')}")
    for fm in res["frontmatter"]:
        if fm["ok"]:
            print(f"[ OK ] frontmatter {fm['file']}")
    line = f"[豁免] {len(res['exempted_files'])} file(s)"
    if res["exempted_files"]:
        line += f": {', '.join(res['exempted_files'][:5])}"
    if res.get("exempted_hits"):
        line += f"（内含源侧 token/语义命中 {res['exempted_hits']} 处，按职责豁免·信息性）"
    print(line)
    print(f"files scanned: {res['files_scanned']} text / {res['skill_md_count']} SKILL.md")
    print(f"RESULT: {res['result']} ({len(res['hard'])} hard, {len(res['soft'])} soft, {len(res['waived'])} waived)")


def print_pair(res: dict):
    print(f"== pair: {res['src']} -> {res['dst']} ==")
    if res["missing_in_target"]:
        print(f"[缺失] 源有/目标无 ({len(res['missing_in_target'])}): {', '.join(res['missing_in_target'][:20])}")
    if res["extra_in_target"]:
        print(f"[多余] 目标有/源无 ({len(res['extra_in_target'])}): {', '.join(res['extra_in_target'][:20])}")
    for f in res["files"]:
        print(f"-- {f['status']}: {f['rel']} --")
        for h in f["hunks"]:
            print(f"  [{h['kind']}] @@ src:{h['src_start']} dst:{h['dst_start']} @@")
            for line in h["removed"]:
                print(f"    - {line}")
            for line in h["added"]:
                print(f"    + {line}")
    print(f"hunks: expected-ish={res['expected_hunks']} review={res['review_hunks']}")
    verdict = "RED" if res["missing_in_target"] else "GREEN"
    print(f"RESULT: {verdict}")


def selftest() -> int:
    results = []

    def check(name, cond, detail=""):
        results.append((name, bool(cond), detail))

    tmp = Path(tempfile.mkdtemp(prefix="port_check_selftest_"))
    try:
        fm = '---\nname: demo-skill\ndescription: "selftest fixture"\n---\n\n'

        s1 = tmp / "s1" / "demo-skill"
        s1.mkdir(parents=True)
        (s1 / "SKILL.md").write_text(fm + "调用 `AskUserQuestion` 请示。\n", encoding="utf-8")
        r1 = scan_tree(tmp / "s1")
        check("red-token", r1["result"] == "RED" and any(f["kind"] == "token" for f in r1["hard"]), str(r1["hard"][:1]))

        s2 = tmp / "s2" / "demo-skill"
        s2.mkdir(parents=True)
        (s2 / "SKILL.md").write_text(fm + "调用 `todowrite` 与 `question` 同步。\n", encoding="utf-8")
        r2 = scan_tree(tmp / "s2")
        check("case-sensitive-green", r2["result"] == "GREEN", str(r2["hard"][:1]))

        s3 = tmp / "s3" / "demo-skill"
        s3.mkdir(parents=True)
        (s3 / "SKILL.md").write_text('---\nname: Wrong_Name\ndescription: "x"\n---\n\n正文\n', encoding="utf-8")
        r3 = scan_tree(tmp / "s3")
        check("frontmatter-red", r3["result"] == "RED" and any(f["kind"] == "frontmatter" for f in r3["hard"]), str(r3["hard"][:1]))

        s4 = tmp / "s4" / "demo-skill"
        s4.mkdir(parents=True)
        (s4 / "SKILL.md").write_text(fm + '示例: launch(subagent_type="general", task="x") 且 response_language="中文"\n', encoding="utf-8")
        r4 = scan_tree(tmp / "s4")
        check("semantic-red", r4["result"] == "RED" and any(f["kind"] == "semantic" for f in r4["hard"]), str(r4["hard"][:2]))

        s7 = tmp / "s7" / "demo-skill"
        s7.mkdir(parents=True)
        (s7 / "SKILL.md").write_text(
            fm + '严禁 `subagent_type="search"`；opencode 无 `response_language` 参数。\n', encoding="utf-8")
        r7 = scan_tree(tmp / "s7")
        check("negation-downgrade", r7["result"] == "GREEN" and len(r7["soft"]) >= 2, str(r7["hard"][:2]))

        s8 = tmp / "s8" / "demo-skill"
        s8.mkdir(parents=True)
        (s8 / "SKILL.md").write_text(
            fm + "Playwright 示例: `const browser = await chromium.launch();`\n", encoding="utf-8")
        (s8 / "runner.py").write_text(
            "browser = p.chromium.launch(headless=True)\nrelaunch(3)\n", encoding="utf-8")
        r8 = scan_tree(tmp / "s8")
        check("library-method-launch-green", r8["result"] == "GREEN", str(r8["hard"][:2]))

        s9 = tmp / "s9" / "demo-skill"
        s9.mkdir(parents=True)
        (s9 / "SKILL.md").write_text(
            fm + '示例: launch(task="x")  # port-check-waive: 已裁误报——历史说明样例\n', encoding="utf-8")
        r9 = scan_tree(tmp / "s9")
        check("waive-downgrade", r9["result"] == "GREEN" and len(r9["waived"]) >= 1 and not r9["hard"],
              str(r9["hard"][:2]) + f" waived={len(r9['waived'])}")

        src = tmp / "p" / "src" / "demo-skill"
        dst = tmp / "p" / "dst" / "demo-skill"
        src.mkdir(parents=True)
        dst.mkdir(parents=True)
        (src / "SKILL.md").write_text(
            fm + "Use TodoWrite now\na\nb\nc\nd\ne\nf\nalpha\nshared line\n", encoding="utf-8")
        (dst / "SKILL.md").write_text(
            fm + "Use todowrite now\na\nb\nc\nd\ne\nf\nbeta\nshared line\n", encoding="utf-8")
        (src / "extra.md").write_text("src only\n", encoding="utf-8")
        (dst / "local.md").write_text("dst only\n", encoding="utf-8")
        (src / "asset.bin").write_bytes(b"\x00\x01")
        (dst / "asset.bin").write_bytes(b"\x00\x01")
        r5 = pair_trees(src, dst)
        kinds = [h["kind"] for f in r5["files"] for h in f["hunks"]]
        check("pair-missing", "extra.md" in r5["missing_in_target"], str(r5["missing_in_target"]))
        check("pair-extra", "local.md" in r5["extra_in_target"], str(r5["extra_in_target"]))
        check("pair-classify", "expected-ish" in kinds and "review" in kinds, str(kinds))

        src2 = tmp / "p2" / "src" / "demo-skill"
        dst2 = tmp / "p2" / "dst" / "demo-skill"
        src2.mkdir(parents=True)
        dst2.mkdir(parents=True)
        (src2 / "SKILL.md").write_text(fm + "Use TodoWrite now\nalpha\n", encoding="utf-8")
        (dst2 / "SKILL.md").write_text(fm + "Use todowrite now\nbeta\n", encoding="utf-8")
        r5b = pair_trees(src2, dst2)
        kinds2 = [h["kind"] for f in r5b["files"] for h in f["hunks"]]
        check("pair-mixed", "mixed" in kinds2, str(kinds2))

        s6 = tmp / "s6" / "trae-to-opencode-migration"
        s6.mkdir(parents=True)
        (s6 / "SKILL.md").write_text(
            '---\nname: trae-to-opencode-migration\ndescription: "fixture"\n---\n\n映射说明: `AskUserQuestion` → `question`\n',
            encoding="utf-8")
        r6 = scan_tree(tmp / "s6")
        check("exempt-reported", r6["result"] == "GREEN" and len(r6["exempted_files"]) == 1 and r6["exempted_hits"] >= 1,
              str(r6["exempted_files"]) + f" hits={r6['exempted_hits']}")

        s6b = tmp / "s6b" / "trae-to-opencode-migration"
        s6b.mkdir(parents=True)
        (s6b / "SKILL.md").write_text('---\nname: bad-name\ndescription: "fixture"\n---\n\nx\n', encoding="utf-8")
        r6b = scan_tree(tmp / "s6b")
        check("exempt-frontmatter-still-checked", r6b["result"] == "RED", str(r6b["hard"][:1]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    ok = True
    for name, passed, detail in results:
        print(f"[{'PASS' if passed else 'FAIL'}] selftest:{name}" + (f"  {detail}" if not passed and detail else ""))
        ok = ok and passed
    print(f"SELFTEST {'PASS' if ok else 'FAIL'} ({sum(1 for _, p, _ in results if p)}/{len(results)})")
    return 0 if ok else 1


def usage() -> int:
    print(__doc__)
    return 2


def main(argv) -> int:
    args = list(argv)
    json_mode = "--json" in args
    args = [a for a in args if a != "--json"]
    strict = "--strict" in args
    if strict:
        args.remove("--strict")
    if not args or args[0] in ("-h", "--help"):
        return usage()
    if args[0] in ("--selftest", "selftest"):
        return selftest()
    if args[0] == "scan" and len(args) == 2:
        root = Path(args[1])
        if not root.is_dir():
            print(f"错误: 目录不存在: {root}")
            return 2
        res = scan_tree(root)
        print(json.dumps(res, ensure_ascii=False, indent=2)) if json_mode else print_scan(res)
        return 0 if res["result"] == "GREEN" else 1
    if args[0] == "pair" and len(args) == 3:
        src, dst = Path(args[1]), Path(args[2])
        if not src.is_dir() or not dst.is_dir():
            print("错误: src/dst 目录必须均存在")
            return 2
        res = pair_trees(src, dst)
        print(json.dumps(res, ensure_ascii=False, indent=2)) if json_mode else print_pair(res)
        if res["missing_in_target"]:
            return 1
        if strict and res["review_hunks"]:
            return 1
        return 0
    return usage()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
