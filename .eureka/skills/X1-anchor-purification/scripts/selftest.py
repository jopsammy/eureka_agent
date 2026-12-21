#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
selftest.py — X1-anchor-purification 双器械自检（回归测试）

用途
----
一条命令验证 `purify_scan.py` 与 `verify_routing.py` 的核心行为未回退：
  T1 重叠 --root 去重（**含非空转守卫**：必须在真实重叠 root 下验证；同一文件不得重复计数 / 重复报互打；定位成功但 `.eureka/specs` 下无 md（**环境无样本**）→ 判**当前不可判定**，显式打 `[SKIP]`，不判夹具红/绿）
  T2 参数错误退出码（purify_scan / verify_routing 均为 1）
  T3 fam.json 字符串 glob 容错（WARN + 仍归类；新增形态断言「glob 已包为单元素数组、未被逐字符拆散」+ 拆散守卫「非匹配路径不得被该私有族归类」）
  T4 fam.json 数组 glob 归类（字面 + 通配）
  T5 单文件自相矛盾 → 不得判 SKIP，且只报 self-contradiction
  T6 同目录同原子互打 → 报 cross-anchor，且全判 MUST
  T7 否定语境不计极性（无假矛盾；新增「表格格内否定语境不得凭空报」用例 + 「同键无否定语境应报」正对照）
  T8 verify_routing 断链 / 模板占位符区分 + 退出码 2
  T9 锚点资格闸门：模板件/技能资产 → 非锚点（N/A），真锚点不误杀
  T10 「大而干净」出口：≥20KB 且零腐败、无历史层证据 → SKIP（不得落 MAYBE）
  T11 跨目录同原子互打：根 note（声明任务契约）<-> 子目录 spec 可被检出
  T12 F-A 层级聚合：强历史标题的整棵子树计入（含中性父标题对照）
  T13 词表补入：「更新日志」族进入强词表 → R_head_blocks 非空
  T14 必守阴性对照 B：宽词祖先（历史/旧/路由表）不得继承、不作结构性证据
  T15 空体强标题（## 更新日志 紧邻子标题）仍作结构性历史层证据
  T16 必守阴性对照 A：全勾大清单（≥20KB）仍判 SKIP，不被层级聚合误吞
  T17 闸门 A 回归（合成版·阳性）：更新日志大子树 ≥50KB → 档位非 SKIP
  T18 F-C per-object 极性识别：异体系兼容（不得退回文件级判定）+ 词边界 + 区间护栏
  T19 R10 可注入配置：默认零项目专有词 + `--config` 覆盖生效（含部分覆盖与非空转对照）
  T20 三样本对照矩阵：≥6 条必守阴性对照（R6 三条 + R7 三条）逐条标签化 + 回看护栏专项守护
  T21 归档默认剪枝 + 显式开启仍判 artifact（双向契约）：默认不扫 archive/；--include-archive 后归档仍判 artifact（不得为 anchor，防静默收编）；CLAUDE.md 永久排除 / 留痕不再收编 / 缝接表默认 SKIP
  T22 沿链遍历：A→B→C 断链归因到第 2 跳 / `--depth` 护栏由参数驱动 / 环形互引防死循环
  T23 v7：grade 次序修复（L_max≥1500 不被闸门 A 短路 → SHOULD；无长行大而干净仍 SKIP）+ conv_scout 线索纯函数（对/负例）

用法
----
  python <skill>/scripts/selftest.py
  python <skill>/scripts/selftest.py --root d:/other/project   # 显式给工程根（T1 用）
  python <skill>/scripts/selftest.py --verbose                 # 逐条展开每个断言

退出码：0 = 全通过；1 = 有失败项。

控制台版式：`=` 重线（横幅 / 结论）→ `-` 轻线（测试组表格）→ 组行
`[Tn]  计数  状态  名称`（状态**前置**，人眼沿左列扫 FAIL 即可）。默认**按组折叠**，
某组有失败则自动展开其逐条明细。颜色**默认关**：仅当环境变量 `AP_COLOR` ∈ {1,on,yes,true}
**且** `sys.stdout.isatty()` 时启用，且只着「FAIL / 结论状态词」。管道 / 捕获路径
`isatty()=False` → 无 ANSI 转义。
环境：纯标准库；临时文件写入系统 temp，用后即删；并设 `sys.dont_write_bytecode` 不留字节码缓存。
说明：T1 需在**真实重叠 root** 下验证，故会自动上溯定位工程根；定位失败则 **T1 判失败**
（不得静默通过——否则测试会空转，无法守护去重修复）。定位成功但 `.eureka/specs` 下无 md
（**环境无样本**）时，判**当前不可判定**（显式打 `[SKIP]` 标记），不判夹具红/绿。
"""

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True   # 自检不留痕：不生成 __pycache__（importlib 导入 purify_scan/verify_routing 的副产物）

def _setup_console():
    """控制台编码策略：**不覆盖**编码，只放宽 errors。

    stdout 走管道 / 重定向时，字节由下游按本机 ANSI 代码页解码（中文 Windows = GBK），
    强写 UTF-8 会致中文乱码；保留原生编码则直连控制台与管道两路各自正确。
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass


_setup_console()

# ------------------------------------------------ 颜色（默认关；管道 / 捕获路径零污染）
C_OK = C_WARN = C_ERR = C_OFF = ""


def _init_color():
    """克制性着色：`AP_COLOR` 取真值 **且** stdout 为 tty 才启用；任一不满足即整体关闭。

    默认关的理由：① 管道 / 捕获路径 isatty()=False，agent 侧不应看到 ANSI 转义；
    ② Windows 下 Python 走 WriteConsoleW，VT 序列是否被解释取决于宿主，未解释时会打出
    `←[31m` 字面量（新的乱码源）。故不进默认路径，失败静默降级为零副作用。
    """
    global C_OK, C_WARN, C_ERR, C_OFF
    if os.environ.get("AP_COLOR", "").strip().lower() not in ("1", "on", "yes", "true"):
        return
    try:
        if not sys.stdout.isatty():
            return
    except Exception:
        return
    C_OK, C_WARN, C_ERR, C_OFF = "\033[32m", "\033[33m", "\033[31m", "\033[0m"


_init_color()

HEAVY = "=" * 68
LIGHT = "-" * 68
HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
FAIL = []
CHECKS = [0]        # 断言总数（仅用于结果行报告，不参与判定）
GROUPS = []         # 已完成的测试组（供结论行统计）
_CUR = [None]       # 当前测试组
_STARTED = [False]  # 组表格是否已起头（分隔线只打一次）
VERBOSE = [False]   # --verbose：逐条展开（默认按组折叠，失败组自动展开）


def group(tid, name):
    """开始一个测试组（上一个组在此收束并输出）。"""
    _flush()
    _CUR[0] = {"id": tid, "name": name, "passed": 0, "failed": 0, "items": []}


def check(cond, label):
    """记录一条断言。**只改输出路径**：判定 / 计数 / FAIL 汇总逻辑与改前一致。"""
    CHECKS[0] += 1
    ok = bool(cond)
    g = _CUR[0]
    g["items"].append(("PASS" if ok else "FAIL", label))
    if ok:
        g["passed"] += 1
    else:
        g["failed"] += 1
        FAIL.append(label)


def _flush():
    """收束当前组：默认折叠为一行；该组有失败或 --verbose 时展开逐条明细。"""
    g = _CUR[0]
    if g is None:
        return
    _CUR[0] = None
    if not _STARTED[0]:
        print("")
        print(LIGHT)
        _STARTED[0] = True
    stat = "FAIL" if g["failed"] else "PASS"
    if g["failed"]:
        stat = C_ERR + stat + C_OFF
    print(" [%s]  %-6s %s  %s"
          % (g["id"], "%d/%d" % (g["passed"], g["passed"] + g["failed"]), stat, g["name"]))
    if VERBOSE[0] or g["failed"]:
        for st, label in g["items"]:
            if st == "FAIL":
                print("        [%s%s%s] %s" % (C_ERR, st, C_OFF, label))
            else:
                print("        [%s] %s" % (st, label))
    GROUPS.append(g)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(*args):
    """子进程调用：**不显式指定 encoding**，使两侧同取 `locale.getpreferredencoding(False)`。

    器械脚本已不再强制 stdout 为 UTF-8；此处硬写 `encoding="utf-8"` 会在中文 Windows 上把
    子进程的 GBK 字节误当 UTF-8 解码。`errors="replace"` 仅防解码抖动直接崩溃。
    """
    return subprocess.run([PY] + list(args), capture_output=True, text=True,
                          errors="replace", creationflags=(0x08000000 if os.name == "nt" else 0))


def find_project_root(start):
    """自 start 向上找到含 `.eureka/` 的目录（= 工程根）。找不到返回 None。"""
    cur = os.path.abspath(start)
    while True:
        if os.path.isdir(os.path.join(cur, ".eureka")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return None
        cur = parent


def main():
    ap = argparse.ArgumentParser(description="X1-anchor-purification 双器械自检")
    ap.add_argument("--root", default=None,
                    help="T1 去重测试用的工程根（默认自动上溯定位；定位失败则 T1 判失败）")
    ap.add_argument("--verbose", action="store_true",
                    help="逐条展开每个断言（默认按组折叠，失败组自动展开）")
    ns = ap.parse_args()

    VERBOSE[0] = ns.verbose
    print(HEAVY)
    print(" selftest · X1-anchor-purification 双器械回归（退出码 0 = 全通过）")
    print(" mode  = %s" % ("verbose（逐条展开）" if ns.verbose
                            else "fold（按组折叠，失败自动展开）"))

    ps = load("ps", os.path.join(HERE, "purify_scan.py"))
    vr = load("vr", os.path.join(HERE, "verify_routing.py"))
    tmp = tempfile.mkdtemp(prefix="ap_selftest_")
    try:
        group("T1", "重叠 --root 去重（含「非空转」守卫）")
        root = ns.root or find_project_root(HERE)
        # 注意：sub 用 `os.path.join(root, ".eureka/specs")` 制造**路径拼写不一致**
        # （`…\.eureka/specs` vs 遍历 `…\.eureka\specs`）—— 这是该 bug 的真实触发条件；
        # 若两者拼写一致，即使旧逻辑（key=p）也能去重，测试会**空转**。
        sub = os.path.join(root, ".eureka/specs") if root else ""
        if not (root and os.path.isdir(sub)):
            check(False, "T1 无法定位工程根或 .eureka/specs → 不得空转通过 (root=%r)" % root)
        else:
            # F-D（R4）：collect_files 现返回 (files, dropped)；本用例只取 files
            root_only = ps.collect_files([root], ps.CLASSIC_FAMILIES, 0, ps.DEFAULT_SKIP)[0]
            sub_only = ps.collect_files([sub], ps.CLASSIC_FAMILIES, 0, ps.DEFAULT_SKIP)[0]
            files = ps.collect_files([sub, root], ps.CLASSIC_FAMILIES, 0, ps.DEFAULT_SKIP)[0]
            keys = [os.path.normcase(os.path.realpath(p)) for p in files]
            naive = len(sub_only) + len(root_only)
            if not sub_only:
                # 器械自检纪律（AGENTS §4.13）：观测动作未发生（环境无样本）→ 不判夹具红/绿，
                # 显式标「当前不可判定」。否则「环境无样本」会被误当「夹具失效」= 器械假红。
                print("        [SKIP] T1 环境无样本（.eureka/specs 下无 md）→ 去重守卫本次不可判定"
                      "（既非夹具红、亦非夹具绿）")
            else:
                check(len(keys) == len(set(keys)),
                      "重叠 root 下无重复文件 (dedup=%d, naive=%d)" % (len(keys), naive))
                check(len(sub_only) > 0 and naive > len(files),
                      "重叠真实存在 → 测试非空转 (sub=%d + root=%d = %d > dedup=%d)"
                      % (len(sub_only), len(root_only), naive, len(files)))

        group("T2", "参数错误退出码")
        r = run(os.path.join(HERE, "purify_scan.py"), "--root", os.path.join(tmp, "nope"))
        check(r.returncode == 1, "purify_scan 无效 root -> rc=1 (got %d)" % r.returncode)
        r = run(os.path.join(HERE, "verify_routing.py"),
                "--root", os.path.join(tmp, "nope"), "--docs", os.path.join(tmp, "nope"))
        check(r.returncode == 1, "verify_routing 无效路径 -> rc=1 (got %d)" % r.returncode)

        group("T3", "fam.json 字符串 glob 容错")
        fam = os.path.join(tmp, "fam.json")
        with open(fam, "w", encoding="utf-8") as f:
            json.dump({"families": [{"name": "roadmap", "glob": "**/ROADMAP.md"}]}, f)
        fams = ps.build_families(fam)
        check(fams[0][0] == "roadmap", "字符串 glob 的私有族已被注入")
        check(ps.classify_family("a/b/ROADMAP.md", [fams[0]])[0] == "roadmap",
              "字符串 glob 仍可归类（未被逐字符拆散）")
        check(list(fams[0][1]) == ["**/ROADMAP.md"],
              "字符串 glob 已包为单元素数组（未被逐字符拆散）(got %r)" % (list(fams[0][1]),))
        check(ps.classify_family("a/b/OTHER.md", [fams[0]])[0] != "roadmap",
              "拆散守卫：非匹配路径不得被该私有族归类（glob 退化为通配即失败）")

        group("T4", "私有族数组 glob 归类")
        fam2 = os.path.join(tmp, "fam2.json")
        with open(fam2, "w", encoding="utf-8") as f:
            json.dump({"families": [{"name": "adr", "glob": ["**/ADR/*.md", "**/adr-*.md"]}]}, f)
        f2 = [ps.build_families(fam2)[0]]
        check(ps.classify_family("x/ADR/0001-foo.md", f2)[0] == "adr", "数组 glob 字面命中")
        check(ps.classify_family("x/adr-0002-bar.md", f2)[0] == "adr", "数组 glob 通配命中")

        group("T5", "单文件自相矛盾：不得判 SKIP")
        d = os.path.join(tmp, "spec_x")
        os.makedirs(d)
        with open(os.path.join(d, "spec.md"), "w", encoding="utf-8") as f:
            f.write("# spec\n\n交接状态：草稿\n\n" + "填充\n" * 200 + "\n交接状态：已完成\n")
        out = os.path.join(tmp, "o.json")
        run(os.path.join(HERE, "purify_scan.py"), "--root", d, "--min-bytes", "1", "--json", out)
        rep = json.load(open(out, encoding="utf-8"))
        check(rep["rows"][0]["grade"] != "SKIP",
              "自相矛盾文件不得 SKIP (got %s)" % rep["rows"][0]["grade"])
        check(any(c["type"] == "self-contradiction" for c in rep["contradictions"]),
              "self-contradiction 被检出")
        check(not any(c["type"] == "cross-anchor" for c in rep["contradictions"]),
              "单文件不误报 cross-anchor")

        group("T6", "同目录同原子互打")
        d2 = os.path.join(tmp, "spec_y")
        os.makedirs(d2)
        for fn, head in (("spec.md", "交接状态：未闭合\n"), ("checklist.md", "交接状态：已完成\n")):
            open(os.path.join(d2, fn), "w", encoding="utf-8").write(head + "x\n" * 200)
        out2 = os.path.join(tmp, "o2.json")
        run(os.path.join(HERE, "purify_scan.py"), "--root", d2, "--min-bytes", "1", "--json", out2)
        rep2 = json.load(open(out2, encoding="utf-8"))
        check(any(c["type"] == "cross-anchor" for c in rep2["contradictions"]), "cross-anchor 被检出")
        check(all(r["grade"] == "MUST" for r in rep2["rows"]), "cross-anchor 目录全判 MUST")

        group("T7", "否定语境不误报")
        check(ps.self_polarity_both("交接状态：本项不得据此判定为未闭合，S3a 已闭合\n") is None,
              "否定语境不计极性")
        check(ps.self_polarity_both(
                  "- [x] Task 1: 已闭合\n| Task 1 | 不得据此判定为未开始 |\n") is None,
              "否定语境（表格格内）不计极性 → 不得凭空报自相矛盾")
        check(ps.self_polarity_both("| Task 1 | 已闭合 |\n| Task 1 | 未开始 |\n") is not None,
              "正对照：同对象键且无否定语境 → 应报（防断言空转）")

        group("T8", "verify_routing 断链 / 占位符")
        proj = os.path.join(tmp, "proj")
        os.makedirs(os.path.join(proj, "docs", "archive", "anchors", "note"))
        os.makedirs(os.path.join(proj, ".eureka", "specs"))
        open(os.path.join(proj, "docs", "archive", "anchors", "note", "01_ok.md"), "w").write("x")
        open(os.path.join(proj, ".eureka", "specs", "a.md"), "w", encoding="utf-8").write(
            "[g](file:///x/docs/archive/anchors/note/01_ok.md)\n"
            "[b](file:///x/docs/archive/anchors/note/99_missing.md)\n"
            "[t](archive/assets/skill/<旧名>_v1_<日期>快照.md)\n")
        rout = os.path.join(tmp, "r.json")
        r = run(os.path.join(HERE, "verify_routing.py"), "--root", proj,
                "--docs", os.path.join(proj, "docs"), "--json", rout)
        rj = json.load(open(rout, encoding="utf-8"))
        check(r.returncode == 2, "存在真断链 -> rc=2 (got %d)" % r.returncode)
        check(rj["resolved"] == 1, "resolved=1 (got %d)" % rj["resolved"])
        check(len(rj["broken_real"]) == 1, "真断链识别正确")
        check(len(rj["broken_placeholder"]) == 1, "模板占位符单列且不计真断链")
        check(vr.is_placeholder("archive/x/<旧名>.md") and not vr.is_placeholder("archive/x/a.md"),
              "is_placeholder 判定正确")

        group("T9", "锚点资格闸门：非锚点不参与四档")
        d9 = os.path.join(tmp, "elig")
        os.makedirs(os.path.join(d9, ".eureka", "skills", "some-skill"))
        os.makedirs(os.path.join(d9, ".eureka", "specs", "t"))
        with open(os.path.join(d9, "xxx-note-template.md"), "w", encoding="utf-8") as f:
            f.write("# t\n\n" + "| a | b |\n|---|---|\n" * 40 + "\n填入 {DEPLOY_TIMESTAMP}\n")
        with open(os.path.join(d9, ".eureka", "skills", "some-skill", "SKILL.md"), "w", encoding="utf-8") as f:
            f.write("# skill\n\n" + "x" * 30000 + "\n")
        with open(os.path.join(d9, ".eureka", "specs", "t", "spec.md"), "w", encoding="utf-8") as f:
            f.write("# spec\n\n交接状态：未闭合\n\n" + "y\n" * 500)
        out9 = os.path.join(tmp, "o9.json")
        run(os.path.join(HERE, "purify_scan.py"), "--root", d9, "--min-bytes", "1", "--json", out9)
        r9 = json.load(open(out9, encoding="utf-8"))
        by = {os.path.basename(x["path"]): x for x in r9["rows"]}
        check(by["xxx-note-template.md"]["eligibility"] == "artifact",
              "文件名含 template → artifact（族归类不改写资格）")
        check(by["xxx-note-template.md"]["grade"] == "N/A",
              "非锚点档位记 N/A（不参与四档）")
        check(by["SKILL.md"]["eligibility"] == "asset", "skills/ 下资产 → asset")
        check(by["spec.md"]["eligibility"] == "anchor" and by["spec.md"]["grade"] != "N/A",
              "真锚点仍为 anchor 且正常判档（不误杀）")

        group("T10", "「大而干净」出口")
        d10 = os.path.join(tmp, "cleanbig")
        os.makedirs(d10)
        with open(os.path.join(d10, "big-clean.md"), "w", encoding="utf-8") as f:
            f.write("# 开发报告\n\n" + "实现细节说明，无历史层、无腐败。\n" * 1200)
        out10 = os.path.join(tmp, "o10.json")
        run(os.path.join(HERE, "purify_scan.py"), "--root", d10, "--min-bytes", "1", "--json", out10)
        row10 = json.load(open(out10, encoding="utf-8"))["rows"][0]
        check(row10["S"] >= 20 * 1024, "样本体量 ≥20KB（否则测不到该分支）")
        check(row10["grade"] == "SKIP",
              "大而干净 → SKIP，不得落 MAYBE (got %s)" % row10["grade"])

        group("T11", "跨目录同原子互打（契约声明关联）")
        d11 = os.path.join(tmp, "xdir")
        os.makedirs(os.path.join(d11, ".eureka", "specs", "task-a"))
        with open(os.path.join(d11, "my-current-note.md"), "w", encoding="utf-8") as f:
            f.write("# note\n\n> 任务契约：`.eureka/specs/task-a/`\n\n交接状态：未闭合\n\n" + "n\n" * 300)
        with open(os.path.join(d11, ".eureka", "specs", "task-a", "tasks.md"), "w", encoding="utf-8") as f:
            f.write("# tasks\n\n交接状态：已完成\n\n" + "- [x] t\n" * 200)
        out11 = os.path.join(tmp, "o11.json")
        run(os.path.join(HERE, "purify_scan.py"), "--root", d11, "--min-bytes", "1", "--json", out11)
        r11 = json.load(open(out11, encoding="utf-8"))
        check(any(c["type"] == "cross-anchor" for c in r11["contradictions"]),
              "跨目录（根 note <-> 子目录 spec）互打被检出")
        check(any(x["path"].endswith("my-current-note.md") and x["grade"] == "MUST"
                  for x in r11["rows"]), "参与互打的根 note 判 MUST")

        group("T12", "F-A 层级聚合：强历史标题的整棵子树计入")
        _sub = "首版发布，完成基础能力建设与文档编写，详见本节说明。\n" * 6
        hist_text = ("# 报告\n\n## 六、更新日志\n\n"
                     "### v1.0.0 - 2026-01-01\n\n" + _sub +
                     "\n### v1.1.0 - 2026-02-01\n\n" + _sub +
                     "\n### v1.2.0 - 2026-03-01\n\n" + _sub)
        neu_text = hist_text.replace("## 六、更新日志", "## 使用说明")   # 对照：父标题为中性词
        est_h = ps.estimate_R_f(hist_text, len(hist_text))
        est_n = ps.estimate_R_f(neu_text, len(neu_text))
        check(est_h["R_hat"] > 0.5, "层级聚合：历史子树 R~ 显著 (got %s)" % est_h["R_hat"])
        check(any(b.startswith("(继承历史层)") for b in est_h["R_blocks"]),
              "R_blocks 出现「(继承历史层)」条目 (%r)" % est_h["R_blocks"])
        check(not any(b.startswith("(继承历史层)") for b in est_n["R_blocks"]),
              "中性父标题下不继承（无「(继承历史层)」条目）")
        check(est_h["R_hat"] > est_n["R_hat"],
              "历史父标题 R~ > 中性父标题 R~ (%s vs %s)" % (est_h["R_hat"], est_n["R_hat"]))

        group("T13", "词表补入：「更新日志」族进入强词表")
        for word in ("更新日志", "版本历史", "更新记录", "版本记录"):
            t13 = "# t\n\n## %s\n\n" % word + "本节记录若干事项与说明。\n" * 20
            e13 = ps.estimate_R_f(t13, len(t13))
            check(bool(e13["R_head_blocks"]) and word in e13["R_head_blocks"][0],
                  "强词表含「%s」→ R_head_blocks 非空 (got %r)" % (word, e13["R_head_blocks"]))

        group("T14", "必守阴性对照 B（G2b）：宽词祖先不得继承")
        _phrase = "持续推进中的待办事项说明与责任归属记录"
        _t14_body = "\n".join("- [ ] 活跃任务 %02d：%s。" % (i, _phrase * 4)
                              for i in range(1, 41))
        check(all(len(x) >= 80 for x in _t14_body.split("\n")),
              "T14 活跃条目每条 ≥80 字符（否则体量守卫空转）")
        check(len(_t14_body) >= 3000, "T14 活跃正文 ≥3000 字符 (got %d)" % len(_t14_body))
        for wide in ("历史", "旧", "路由表"):
            t14 = "# 台账\n\n## %s\n\n### 活跃任务清单\n\n" % wide + _t14_body
            e14 = ps.estimate_R_f(t14, len(t14))
            check(not any(b.startswith("(继承历史层)") for b in e14["R_blocks"]),
                  "宽词「%s」祖先 → 子块未被继承计入" % wide)
            check(not e14["R_head_blocks"],
                  "宽词「%s」不作为结构性历史层证据（R_head_blocks 空）" % wide)
            check(e14["R_hat"] < 0.1, "宽词「%s」R~ 保持低位 (got %s)" % (wide, e14["R_hat"]))

        group("T15", "空体强标题仍作结构性证据")
        t15 = "# t\n\n## 更新日志\n\n### v1.0.0 - 2026-01-01\n\n" + "说明若干。\n" * 10
        e15 = ps.estimate_R_f(t15, len(t15))
        check(bool(e15["R_head_blocks"]),
              "空体强标题「## 更新日志」仍计入 R_head_blocks (got %r)" % e15["R_head_blocks"])

        group("T16", "必守阴性对照 A（G2a）：全勾大清单仍 SKIP")
        d16 = os.path.join(tmp, "allchecked")
        os.makedirs(d16)
        with open(os.path.join(d16, "allchecked.md"), "w", encoding="utf-8") as f:
            f.write("# 清单\n\n## 施工清单\n\n"
                    "- [x] 事项一，说明内容若干。\n"
                    "- [x] 事项二，说明内容若干。\n"
                    "- [x] 事项三，说明内容若干。\n"
                    "- [x] 事项四，说明内容若干。\n\n"
                    + "施工进度说明，全项已勾，无历史层标题。\n" * 1050)
        out16 = os.path.join(tmp, "o16.json")
        run(os.path.join(HERE, "purify_scan.py"), "--root", d16, "--min-bytes", "1", "--json", out16)
        row16 = json.load(open(out16, encoding="utf-8"))["rows"][0]
        check(row16["S"] >= 20 * 1024, "T16 样本 ≥20KB (got %d)" % row16["S"])
        check(row16["R_hat"] >= 0.9,
              "T16 全勾正文确被计入 R~（否则测不到该分支, got %s）" % row16["R_hat"])
        check(row16["grade"] == "SKIP",
              "全勾大清单 → SKIP，不得被层级聚合误吞 (got %s)" % row16["grade"])

        group("T17", "闸门 A 回归（合成版·阳性）：更新日志大子树 ≥50KB 非 SKIP")
        d17 = os.path.join(tmp, "changelogbig")
        os.makedirs(d17)
        # 每个版本块正文 ≈ 7.6KB，共 8 版 ≈ 62KB（≥50KB 体量档）；实测而非依赖计数常量
        _vbody = "本次提交完成了若干能力建设与缺陷修复，详见逐版本说明与验证记录。\n" * 80
        with open(os.path.join(d17, "report-hist.md"), "w", encoding="utf-8") as f:
            f.write("# 项目报告\n\n## 六、更新日志\n\n")
            for i in range(1, 9):
                f.write("### v1.%d.0 - 2026-01-01\n\n" % i + _vbody)
        out17 = os.path.join(tmp, "o17.json")
        run(os.path.join(HERE, "purify_scan.py"), "--root", d17, "--min-bytes", "1", "--json", out17)
        row17 = json.load(open(out17, encoding="utf-8"))["rows"][0]
        check(row17["S"] >= 50 * 1024, "T17 样本 ≥50KB（否则测不到该体量档, got %d）" % row17["S"])
        check(row17["R_hat"] >= 0.8,
              "T17 更新日志子树确被计入 R~（否则测不到该分支, got %s）" % row17["R_hat"])
        check(row17["grade"] != "SKIP",
              "更新日志大子树（有强历史层证据）→ 档位非 SKIP (got %s)" % row17["grade"])

        group("T18", "F-C per-object 极性识别（对象键模型 / 异体系兼容）")
        # (1) 必守阴性对照 C（异体系健康）：**不同**对象键的一闭合一开放 → 不得报
        for a, b in (("步骤 1", "步骤 3"), ("Step 2", "Step 4"),
                     ("里程碑 1", "里程碑 3"), ("REQ-12", "REQ-120")):
            t18 = "- [x] %s: 已完成事项。\n| %s | 未开始 | — |\n" % (a, b)
            check(ps.self_polarity_both(t18) is None,
                  "异体系健康（%s 闭合 / %s 开放）→ 不报 self-contradiction" % (a, b))
        # (2) 异体系**真互打**（同体系同对象键）→ 必须报（证明不是把异体系一律放过）
        for fam in ("步骤 1", "Step 2", "里程碑 1", "REQ-12"):
            t18 = "| %s | 已闭合 |\n| %s | 未开始 |\n" % (fam, fam)
            check(ps.self_polarity_both(t18) is not None,
                  "异体系真互打（%s 同键闭合+开放）→ 检出 self-contradiction" % fam)
        # (3) 词边界：完整数字 token（Task 1 ≠ Task 10 / Task 2 ≠ Task 20）
        check(ps.self_polarity_both("- [x] Task 1: a\n| Task 10 | 未开始 |\n") is None,
              "词边界：Task 1 与 Task 10 是不同对象 → 不报")
        check(ps.self_polarity_both("- [x] Task 2: a\n| Task 20 | 未开始 |\n") is None,
              "词边界：Task 2 与 Task 20 是不同对象 → 不报")
        # (4) 区间语义与护栏：Task 1~10 命中 1..10；跨度越护栏（Task 1-2026）既不展开也不当作 Task 1
        check(ps.self_polarity_both("- [x] Task 1: a\n- 未开始：Task 1~10\n") is not None,
              "区间 `Task 1~10` 命中 Task 1 → 与已闭合冲突 被检出")
        check(ps.self_polarity_both("- [x] Task 1: a\n- 未开始：Task 1-2026\n") is None,
              "区间护栏：`Task 1-2026` 不展开为 1..2026，也不当作 Task 1")
        # (5) 不同对象健康（必守阴性对照 A 的等价合成）：Phase 0 闭合 / Phase 5 开放 → 不报
        check(ps.self_polarity_both("- [x] Phase 0: a\n| Phase 5 | 未开始 |\n") is None,
              "不同对象（Phase 0 闭合 / Phase 5 开放）→ 健康，不得报")
        # (6) 端到端：同对象跨形态（复选框 open <-> 表格 closed）→ self-contradiction 且不得 SKIP
        d18 = os.path.join(tmp, "f_c")
        os.makedirs(d18)
        with open(os.path.join(d18, "tasks.md"), "w", encoding="utf-8") as f:
            f.write("# tasks\n\n- [ ] Task 2: 抽取原文\n\n"
                    + "填充说明若干。\n" * 260
                    + "\n| Task 2 | general | 已完成 |\n")
        out18 = os.path.join(tmp, "o18.json")
        run(os.path.join(HERE, "purify_scan.py"), "--root", d18, "--min-bytes", "1", "--json", out18)
        r18 = json.load(open(out18, encoding="utf-8"))
        check(any(c["type"] == "self-contradiction" for c in r18["contradictions"]),
              "端到端：复选框 open <-> 表格 closed 同对象 → self-contradiction 被检出")
        check(r18["rows"][0]["grade"] != "SKIP",
              "端到端：命中 self-contradiction 的文件不得 SKIP (got %s)" % r18["rows"][0]["grade"])

        group("T19", "R10 可注入配置（默认零专有词 + 覆盖生效）")
        # (1) K2：默认值不得固化项目专有词
        check("核文件/" not in ps.ASSET_PATH_MARKERS
              and "/frozen-examples/" not in ps.ASSET_PATH_MARKERS,
              "默认 ASSET_PATH_MARKERS 零项目专有词 (got %s)" % (ps.ASSET_PATH_MARKERS,))
        check(ps.OBJ_RANGE_SPAN_MAX == ps.DEFAULT_OBJ_RANGE_SPAN_MAX == 50,
              "区间护栏有默认值 50 且为可注入项（非裸硬编码）")
        # (2) 非空转对照：未注入时专有路径**不**判 asset、护栏取默认值
        check(ps.eligibility("D:/x/核文件/a.md", "a.md", "anchor", "t")[0] != "asset",
              "未注入时 `核文件/` 不生效 → 非 asset（证明注入确有作用；v4 后无归属即 unclassified）")
        check(ps._obj_key_matches("Task 1-20") != [],
              "未注入时 span=50 → `Task 1-20` 按区间展开")
        # (3) K1：注入覆盖生效
        cfg19 = os.path.join(tmp, "cfg19.json")
        with open(cfg19, "w", encoding="utf-8") as f:
            json.dump({"asset_path_markers": ["/skills/", "核文件/"],
                       "obj_range_span_max": 12}, f, ensure_ascii=False)
        applied19 = ps.apply_config(cfg19)
        check(set(applied19) == {"asset_path_markers", "obj_range_span_max"},
              "apply_config 回显实际生效键 (got %s)" % applied19)
        check("核文件/" in ps.ASSET_PATH_MARKERS, "注入后素材标记含项目专有词")
        check(ps.eligibility("D:/x/核文件/a.md", "a.md", "anchor", "t")[0] == "asset",
              "注入后 `核文件/` 路径 → asset（覆盖生效，非空转）")
        check(ps.OBJ_RANGE_SPAN_MAX == 12, "注入后区间护栏 = 12")
        check(ps._obj_key_matches("Task 1-20") == [],
              "注入 span=12 后 `Task 1-20` 越护栏 → 不展开（护栏确由配置驱动）")
        # (4) 部分覆盖：未给键保持前值；词表为**覆盖**而非追加
        cfg19b = os.path.join(tmp, "cfg19b.json")
        with open(cfg19b, "w", encoding="utf-8") as f:
            json.dump({"hist_head_terms": "(归档|历史)"}, f, ensure_ascii=False)
        ps.apply_config(cfg19b)
        check(ps.ASSET_PATH_MARKERS == ("/skills/", "核文件/"),
              "部分覆盖：未给 asset_path_markers 时保持前值（不重置）")
        check(ps.HIST_HEAD_RE.search("归档") and not ps.HIST_HEAD_RE.search("路由表"),
              "hist_head_terms 为覆盖语义（旧词 `路由表` 不再命中）")
        # (5) 复位，避免污染后续用例与调用方上下文
        ps.ASSET_PATH_MARKERS = ps.DEFAULT_ASSET_PATH_MARKERS
        ps.OBJ_RANGE_SPAN_MAX = ps.DEFAULT_OBJ_RANGE_SPAN_MAX
        ps.HIST_HEAD_RE = re.compile(ps.DEFAULT_HIST_HEAD_PATTERN, re.I)
        ps.HIST_STRONG_HEAD_RE = re.compile(ps.DEFAULT_HIST_STRONG_HEAD_PATTERN, re.I)
        ps.HIST_LINE_RE = re.compile(ps.DEFAULT_HIST_LINE_PATTERN)

        group("T20", "三样本对照矩阵（≥6 条必守阴性对照；逐条带标签可定位）")
        # 矩阵以「真实三样本的等价合成样本」承载（**可移植**：不含项目绝对路径与专有词）。
        # 目的：任一必守阴性对照被回退/破坏 → 本段 check FAIL → rc≠0（**非空转**）。
        # [矩阵 R6-A] 全勾清单不得被层级聚合误吞（函数级 + 端到端双断言）
        _m20a = "# tasks\n\n" + "- [x] 已完成事项一行\n" * 400
        _e20a = ps.estimate_R_f(_m20a, len(_m20a))
        check(not _e20a["R_head_blocks"],
              "[矩阵 R6-A] 全勾清单（无历史标题）不得进入结构性历史层证据 (got %s)"
              % _e20a["R_head_blocks"])
        _d20a = os.path.join(tmp, "matrix_r6a")
        os.makedirs(_d20a)
        with open(os.path.join(_d20a, "tasks.md"), "w", encoding="utf-8") as f:
            f.write("# tasks\n\n" + "- [x] 已完成事项一行（含足够字符以凑足体量）。\n" * 500)
        _o20a = os.path.join(tmp, "o20a.json")
        run(os.path.join(HERE, "purify_scan.py"), "--root", _d20a,
            "--min-bytes", "1", "--json", _o20a)
        _r20a = json.load(open(_o20a, encoding="utf-8"))["rows"][0]
        check(_r20a["S"] >= 20 * 1024,
              "[矩阵 R6-A] 样本 ≥20KB（否则测不到该分支, got %d）" % _r20a["S"])
        check(_r20a["grade"] == "SKIP",
              "[矩阵 R6-A] 全勾清单（无历史标题）仍须 SKIP，不得被高 R~ 误吞 (got %s)"
              % _r20a["grade"])
        # [矩阵 R6-B] 宽词祖先不得吞活跃子树（三宽词逐项）
        # 样本要点：宽词标题**自身正文为空**（紧邻子标题）→ 若子块被继承，R~ 会 >0；
        # 不得继承时 R~=0。这样断言才只测「继承」而非「宽词块自身正文」。
        for _w in ("历史", "旧", "路由表"):
            _t20 = ("# 文档\n\n## %s\n\n### 活跃任务\n\n" % _w
                    + "当前活跃内容。\n" * 300)
            _e20 = ps.estimate_R_f(_t20, len(_t20))
            check(_e20["R_hat"] < 0.1 and not _e20["R_head_blocks"],
                  "[矩阵 R6-B] 宽词「%s」不得继承、不得作结构性证据 (got R~=%s, %s)"
                  % (_w, _e20["R_hat"], _e20["R_head_blocks"]))
        # [矩阵 R6-C] 档位/证据变化必须可指到实体标题（唯一差异 = 标题词）
        _body20 = "本次提交完成若干能力建设与缺陷修复。\n" * 40
        _tc1 = "# 报告\n\n## 六、更新日志\n\n### v1.0\n\n" + _body20
        _tc2 = "# 报告\n\n## 六、正文附录\n\n### v1.0\n\n" + _body20
        _ec1 = ps.estimate_R_f(_tc1, len(_tc1))
        _ec2 = ps.estimate_R_f(_tc2, len(_tc2))
        check(_ec1["R_head_blocks"] and not _ec2["R_head_blocks"],
              "[矩阵 R6-C] 唯一差异为标题词「更新日志」→ 证据差异可归因实体 (got %s vs %s)"
              % (_ec1["R_head_blocks"], _ec2["R_head_blocks"]))
        # [矩阵 R7-A] 健康进度表（不同对象一闭合一开放）不得被误报
        check(ps.self_polarity_both("- [x] Phase 0: a\n| Phase 5 | 未开始 |\n") is None,
              "[矩阵 R7-A] 不同对象的一闭合一开放 = 健康 → 不报")
        # [矩阵 R7-B] 数字边界与区间语义
        check(ps.self_polarity_both("- [x] Task 1: a\n| Task 10 | 未开始 |\n") is None,
              "[矩阵 R7-B] Task 1 与 Task 10 是不同对象 → 不报")
        check(ps.self_polarity_both("- [x] Task 1: a\n- 未开始：Task 1~10\n") is not None,
              "[矩阵 R7-B] 区间 `Task 1~10` 命中 Task 1 → 报出")
        # [矩阵 R7-C] 异编号体系不得退回文件级判定（健康不报 / 同体系真互打须报）
        for _a, _b in (("步骤 1", "步骤 3"), ("Step 2", "Step 4"),
                       ("里程碑 1", "里程碑 3"), ("REQ-12", "REQ-120")):
            check(ps.self_polarity_both(
                      "- [x] %s: 已完成事项。\n| %s | 未开始 | — |\n" % (_a, _b)) is None,
                  "[矩阵 R7-C] 异体系健康（%s 闭合 / %s 开放）→ 不报" % (_a, _b))
        for _fam in ("步骤 1", "Step 2", "里程碑 1", "REQ-12"):
            check(ps.self_polarity_both(
                      "| %s | 已闭合 |\n| %s | 未开始 |\n" % (_fam, _fam)) is not None,
                  "[矩阵 R7-C] 异体系真互打（%s 同键对立）→ 报出" % _fam)
        # [护栏守护] `(?<![A-Za-z0-9_\-])` 回看护栏：去掉它则 `SubTask 1` 等被误当对象键
        # （GN-004 T4 观察项 3：此前 T18 未守护该护栏）
        check(ps._obj_keys_in("SubTask 1 已闭合") == [],
              "[矩阵 R7-B/护栏] `SubTask 1` 不得被当作 `Task 1`（回看护栏生效）")
        check(ps._obj_keys_in("prefix-task9 已闭合") == [],
              "[矩阵 R7-B/护栏] `prefix-task9` 不得被当作 `Task 9`（回看护栏生效）")
        check(ps._obj_keys_in("Task 1 已闭合") != [],
              "[矩阵 R7-B/护栏] 正对照：`Task 1` 仍须被识别（防断言空转）")

        group("T21", "归档默认剪枝 + 显式开启仍判 artifact（双向契约）")
        d21 = os.path.join(tmp, "elig2")
        for _d in (os.path.join(d21, ".eureka", "specs", "u"),
                   os.path.join(d21, ".eureka", "documents", "archive")):
            os.makedirs(_d)

        def _w21(rel, s):
            with open(os.path.join(d21, rel), "w", encoding="utf-8") as f:
                f.write(s)

        _w21("current-note.md", "# note\n\n交接状态：未闭合\n")
        _w21("CLAUDE.md", "# claude\n\n任意内容\n")
        _w21("plain-log.md", "# log\n\n随手记录。\n")
        _w21(os.path.join(".eureka", "specs", "u", "spec.md"), "# spec\n\n交接状态：未闭合\n")
        _w21(os.path.join(".eureka", "specs", "S阶段缝接表.md"), "# 缝接表\n\n结构性锚点。\n")
        _w21(os.path.join(".eureka", "documents", "20260913_y.md"), "# 留痕\n\n## 一、问题分析\n")
        _w21(os.path.join(".eureka", "documents", "进度-note.md"), "# note\n\n未闭合项：x\n")
        _w21(os.path.join(".eureka", "documents", "archive", "old.md"), "# old\n\n归档副本。\n")
        # (a) 默认剪枝：archive/ 属历史归档（eligibility 判 artifact、**永不进四档**）→ 默认不扫
        out21 = os.path.join(tmp, "o21.json")
        run(os.path.join(HERE, "purify_scan.py"), "--root", d21, "--min-bytes", "1", "--json", out21)
        r21 = json.load(open(out21, encoding="utf-8"))
        b21 = {os.path.basename(x["path"]): x for x in r21["rows"]}
        check("old.md" not in b21,
              "T21(a) 默认参数：archive/ 下归档夹具未被扫到（默认剪枝生效）")
        check(not any(x["path"].endswith("/archive/old.md") for x in r21["rows"]),
              "T21(a) 默认参数：rows/files 计数不含归档夹具")
        check(b21["CLAUDE.md"]["eligibility"] == "excluded" and b21["CLAUDE.md"]["grade"] == "N/A",
              "CLAUDE.md → excluded 且不参与四档（永久排除，人类裁决）")
        check(b21["current-note.md"]["eligibility"] == "anchor",
              "root 直属 current-note.md → anchor（全局入口）")
        check(b21["plain-log.md"]["eligibility"] == "anchor",
              "root 直属非 note 族 → anchor（直属层即全局入口，非兜底）")
        check(b21["spec.md"]["eligibility"] == "anchor",
              "`.eureka/specs/<unit>/spec.md` → anchor（三件套整体）")
        check(b21["S阶段缝接表.md"]["eligibility"] == "anchor"
              and b21["S阶段缝接表.md"]["family"] == "structural"
              and b21["S阶段缝接表.md"]["grade"] == "SKIP",
              "缝接表：识别为 anchor 但档位默认 SKIP（识别 ≠ 要动手）")
        check(any("结构性锚点" in r for r in b21["S阶段缝接表.md"]["reasons"]),
              "structural 的 SKIP 依据是族的结构约定（非内容启发式）")
        check(b21["20260913_y.md"]["eligibility"] == "unclassified"
              and b21["20260913_y.md"]["grade"] == "N/A",
              "`.eureka/documents` 下留痕（无归属）→ unclassified，不进四档")
        check(b21["进度-note.md"]["eligibility"] == "anchor",
              "`.eureka` 下 note 族 + 断面标记 → anchor（挂载 note）")
        check(r21["eligibility_counts"].get("anchor") == 5,
              "锚点计数 = 5（current-note/plain-log/spec/缝接表/进度-note；归档已剪枝不入计数）(got %s)"
              % r21["eligibility_counts"].get("anchor"))
        check(r21["unclassified"] == [b21["20260913_y.md"]["path"]],
              "unclassified 单列且仅 1 项（不再刷 800+ 行）")
        # (b) 显式开启：--include-archive 恢复扫描归档；归档仍判 artifact、**不得为 anchor**（防静默收编）
        out21b = os.path.join(tmp, "o21b.json")
        run(os.path.join(HERE, "purify_scan.py"), "--root", d21, "--min-bytes", "1",
            "--include-archive", "--json", out21b)
        r21b = json.load(open(out21b, encoding="utf-8"))
        b21b = {os.path.basename(x["path"]): x for x in r21b["rows"]}
        check("old.md" in b21b,
              "T21(b) --include-archive：归档夹具被扫到（显式开启生效，非空转）")
        check(b21b["old.md"]["eligibility"] == "artifact" and b21b["old.md"]["grade"] == "N/A",
              "T21(b) 显式开启后归档仍判 artifact（不得为 anchor）→ 不静默收编")
        check(r21b["eligibility_counts"].get("artifact", 0) >= 1,
              "T21(b) 显式开启后 artifact 计数 ≥1 (got %s)"
              % r21b["eligibility_counts"].get("artifact"))
        check(len(r21b["rows"]) == len(r21["rows"]) + 1,
              "T21(b) 显式开启较默认恰多 1 行（归档夹具 old.md）(got %d vs %d)"
              % (len(r21b["rows"]), len(r21["rows"])))
        # 锚点地带可注入（R10：换工程不必改技能本体）；语义为**覆盖**
        cfg21 = os.path.join(tmp, "cfg21.json")
        with open(cfg21, "w", encoding="utf-8") as f:
            json.dump({"anchor_zone_dirs": ["custom-specs"]}, f, ensure_ascii=False)
        check(ps.apply_config(cfg21) == ["anchor_zone_dirs"], "apply_config 回显 anchor_zone_dirs")
        check(ps.ANCHOR_ZONE_DIRS == ("custom-specs",), "注入后锚点地带被替换")
        check(ps.eligibility(os.path.join(d21, "custom-specs", "x.md"), "x.md",
                             "anchor", "正文", roots=[d21], family=None)[0] == "anchor",
              "注入后自定义地带 → anchor（非空转）")
        check(ps.eligibility(os.path.join(d21, ".eureka", "specs", "u", "spec.md"), "spec.md",
                             "anchor", "交接状态：未闭合", roots=[d21],
                             family="spec-triple")[0] == "unclassified",
              "覆盖语义：旧地带（.eureka/specs）不再命中")
        ps.ANCHOR_ZONE_DIRS = ps.DEFAULT_ANCHOR_ZONE_DIRS

        group("T22", "沿链遍历（BFS 沿链下行 + 防环 + 深度上限）")
        d22 = os.path.join(tmp, "chain")
        os.makedirs(os.path.join(d22, "archive"))

        def _w22(rel, s):
            with open(os.path.join(d22, rel), "w", encoding="utf-8") as f:
                f.write(s)

        _w22("A.md", "# A\n\n见 [B](archive/B.md)\n")
        _w22(os.path.join("archive", "B.md"), "# B\n\n见 [C](archive/C.md)\n")   # C 不存在
        _w22(os.path.join("archive", "x.md"), "# x\n\n见 [y](archive/y.md)\n")
        _w22(os.path.join("archive", "y.md"), "# y\n\n见 [x](archive/x.md)\n")
        _liveA = os.path.join(d22, "A.md")
        out22 = os.path.join(tmp, "o22.json")
        p22 = run(os.path.join(HERE, "verify_routing.py"), "--root", d22, "--docs", d22,
                  "--live", _liveA, "--json", out22)
        j22 = json.load(open(out22, encoding="utf-8"))
        check(p22.returncode == 2,
              "A→B→C 且 C 缺失 → 沿链检出 rc=2（改前一跳实现报 OK/0）(got %d)" % p22.returncode)
        check(len(j22["broken_real"]) == 1 and j22["broken_real"][0]["hop"] == 2,
              "断链归因到第 2 跳 (got %s)" % j22["broken_real"])
        check(j22["traversed_files"] >= 2,
              "沿链下行：traversed >= 2 (got %d)" % j22["traversed_files"])
        check("2" in j22["by_hop"], "by_hop 含第 2 跳统计 (got %s)" % list(j22["by_hop"]))
        out22b = os.path.join(tmp, "o22b.json")
        p22b = run(os.path.join(HERE, "verify_routing.py"), "--root", d22, "--docs", d22,
                   "--live", _liveA, "--depth", "1", "--json", out22b)
        j22b = json.load(open(out22b, encoding="utf-8"))
        check(p22b.returncode == 0 and not j22b["broken_real"] and "2" not in j22b["by_hop"],
              "--depth 1 → 不深入第 2 跳（护栏由参数驱动，非空转）")
        out22c = os.path.join(tmp, "o22c.json")
        p22c = run(os.path.join(HERE, "verify_routing.py"), "--root", d22, "--docs", d22,
                   "--live", os.path.join(d22, "archive", "x.md"), "--json", out22c)
        j22c = json.load(open(out22c, encoding="utf-8"))
        check(p22c.returncode == 0 and j22c["resolved"] == 2,
              "环形互引 x<->y → 正常收束且 resolved=2（visited 防环生效）(got %s)"
              % j22c["resolved"])
        group("T23", "v7：grade 次序修复（L_max 不被闸门 A 短路）+ conv_scout 线索")
        meta_long = {"bytes": 60 * 1024, "lmax": 1800, "lmax_no": 1, "lmax_snippet": "",
                     "path": "x", "basename": "x.md"}
        est_clean = {"R_hat": 0.01, "F_hat": 0.1, "R_head_blocks": [], "F_blocks": []}
        step1, reasons1, flags1 = ps.grade(meta_long, est_clean, False, False,
                                           elig="anchor", landing=False, family="note")
        check(step1 == "SHOULD",
              "T23(a) 长行命中不得被闸门 A 短路 → SHOULD（红先证：旧副本此处红）(got %s)" % step1)
        check(any("L_max" in r for r in reasons1), "T23(a) 长行判据进入 reasons")
        meta_short = {"bytes": 60 * 1024, "lmax": 800, "lmax_no": 1, "lmax_snippet": "",
                      "path": "x", "basename": "x.md"}
        step2, reasons2, flags2 = ps.grade(meta_short, est_clean, False, False,
                                           elig="anchor", landing=False, family="note")
        check(step2 == "SKIP", "T23(b) 无长行大而干净 → 仍 SKIP（闸门 A 出口保持）(got %s)" % step2)
        scout_pos = ps.convergence_scout("x 口径更正登记 y 口径更正登记 z 口径更正登记 a 待回填 b 待填充")
        check(scout_pos["corr_chain"] == 3 and scout_pos["open_marks"] == 2,
              "T23(c) conv_scout 计数（corr=3/open=2）(got %r)" % scout_pos)
        scout_neg = ps.convergence_scout("普通文本，无任何标记")
        check(scout_neg["corr_chain"] == 0 and scout_neg["open_marks"] == 0,
              "T23(d) conv_scout 负例（0/0）")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    _flush()
    n_fail = len(FAIL)
    print("")
    print(LIGHT)
    print("")
    print(HEAVY)
    print(" 结论  %s%s%s" % (C_ERR if FAIL else C_OK, "ERROR" if FAIL else "OK", C_OFF))
    print("   组数 = %d    断言 = %d    失败 = %d     exit = %d"
          % (len(GROUPS), CHECKS[0], n_fail, 1 if FAIL else 0))
    print(HEAVY)
    for x in FAIL:
        print("   [%sFAIL%s] %s" % (C_ERR, C_OFF, x))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
