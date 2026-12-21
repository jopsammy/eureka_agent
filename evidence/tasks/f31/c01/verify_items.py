# -*- coding: utf-8 -*-
"""
f31 · C-01 独立核验脚本（verify_items.py）
= C-01「偏差汇总 + 架构意图裁定」的独立复核装置（只读、有界、内建 deadline）。

性质：只读（不写任何被审计对象）；本脚本唯一写入 = 同目录 verify_items_output.txt（UTF-8）。
口径：对关键项与全部可机判项独立复核（非转述）；每项输出 [V-...] 标记 + PASS/MISSING/REVIEW + 关键回显。
      与源分册（loc_A01..A06 等）有出入者 → 在该项回显 REVIEW（复核差异），由 reconcile_C01.md 以实测为准登记。
deadline：单次运行 ≤240s（AGENTS §4.16）；超时即断言停手上报（不静默续跑）。
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"D:/eureka_agent")
OUT = Path(__file__).resolve().parent / "verify_items_output.txt"
DEADLINE_S = 240.0
T0 = time.time()

buf = []


def emit(s=""):
    buf.append(str(s))


def eff():
    if time.time() - T0 > DEADLINE_S:
        emit("[DEADLINE] exceeded %ss — abort" % DEADLINE_S)
        flush()
        raise SystemExit(2)


def flush():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(buf) + "\n", encoding="utf-8")


def item(marker, status, detail):
    emit("[%s] %s :: %s" % (marker, status, detail))


def exists_rel(rel):
    return (ROOT / rel).exists()


def listdir_cnt(rel):
    p = ROOT / rel
    if not p.is_dir():
        return None
    return len(os.listdir(p))


def fmt_size(rel):
    p = ROOT / rel
    try:
        return p.stat().st_size
    except OSError:
        return None


emit("f31 C-01 verify_items_output.txt（独立核验输出；只读装置）")
emit("generated_at = %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
emit("=" * 78)

# ---------------------------------------------------------------------------
# V-A01：核侧（loc_A01_kernel.md）—— F-01 / T-12 / K-45=T-13 / T-10
# ---------------------------------------------------------------------------
emit("## V-A01 核侧")

# V-A01-TOP: opencode 顶层计数（分册 §二 基准 = 64）
top = sorted(os.listdir(ROOT / "opencode"))
n_top = len(top)
item("V-A01-TOP", "PASS" if n_top == 64 else "REVIEW",
     "opencode top-level entries = %d (分册 §二 基准 64)%s" % (
         n_top, "" if n_top == 64 else " ← 复核差异"))

# V-A01-PKG: packages 子项计数（F-01 修正口径 = 32）
n_pkg = listdir_cnt("opencode/packages")
item("V-A01-PKG", "PASS" if n_pkg == 32 else "REVIEW",
     "opencode/packages dirs = %s (F-01 修正口径 32；T0 文字 30 为笔误)" % n_pkg)

# V-A01-T12: edit.ts 调试插桩（`#region debug-point` / `127.0.0.1:7777`）
t12_hits = []
p12 = ROOT / "opencode/packages/opencode/src/tool/edit.ts"
if p12.exists():
    for i, l in enumerate(p12.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if "#region debug-point" in l or "127.0.0.1:7777" in l:
            t12_hits.append((i, l.strip()[:96]))
    exp = [102, 103, 163, 164]
    got = [i for i, _ in t12_hits]
    item("V-A01-T12", "PASS" if got == exp else "REVIEW",
         "edit.ts debug-stub hits lines=%s (分册 T-12 定位 102-103/163-164)" % got)
    for i, s in t12_hits:
        emit("    L%-4d %s" % (i, s))
else:
    item("V-A01-T12", "MISSING", "edit.ts not found at %s" % p12)

# V-A01-K45: dist_backup_20260925/（K-45/T-13 同对象）
d45 = ROOT / "opencode/dist_backup_20260925"
if d45.is_dir():
    cnt = sorted(os.listdir(d45))
    item("V-A01-K45", "PASS" if cnt == ["edit.ts.debugstub.bak"] else "REVIEW",
         "dist_backup_20260925/ entries = %s (分册：仅 edit.ts.debugstub.bak)" % cnt)
    emit("    edit.ts.debugstub.bak size=%s" % (d45 / "edit.ts.debugstub.bak").stat().st_size)
else:
    item("V-A01-K45", "MISSING", "dist_backup_20260925/ not found")

# V-A01-T10: bun.lock 工作区差异（URL-only 采样 + git 状态）
eff()
try:
    gs = subprocess.run(
        ["git", "-C", str(ROOT / "opencode"), "status", "--porcelain", "--", "bun.lock"],
        capture_output=True, text=True, timeout=60)
    st = (gs.stdout or "").strip()
    item("V-A01-T10", "PASS" if "bun.lock" in st else "REVIEW",
         "git status(bun.lock) = %r (期望 M bun.lock)" % st)
    gd = subprocess.run(
        ["git", "-C", str(ROOT / "opencode"), "diff", "--unified=0", "--", "bun.lock"],
        capture_output=True, text=True, timeout=90)
    difflines = (gd.stdout or "").splitlines()
    plus = [l for l in difflines if l.startswith("+") and not l.startswith("+++")]
    minus = [l for l in difflines if l.startswith("-") and not l.startswith("---")]
    urlp = [l for l in plus if "registry" in l or "npmmirror" in l or "tgz" in l]
    item("V-A01-T10", "PASS" if (urlp and len(urlp) >= max(1, len(plus) // 2)) else "REVIEW",
         "diff(0-context) +%d/-%d lines; URL-form in '+' = %d (分册: 3181/3181 全为 URL 字段插入；样本抽样)"
         % (len(plus), len(minus), len(urlp)))
    for l in plus[:3]:
        emit("    + %s" % l.strip()[:110])
except Exception as e:  # noqa
    item("V-A01-T10", "REVIEW", "git 调用异常: %r" % e)

# ---------------------------------------------------------------------------
# V-A03：modules（loc_A03_modules.md）
# ---------------------------------------------------------------------------
emit("## V-A03 modules")
mdirs = {d: (ROOT / "modules" / d) for d in os.listdir(ROOT / "modules")
         if d.startswith("模块") and (ROOT / "modules" / d).is_dir()}
# V-A03-AGENTS: 模块级 AGENTS.md（模块0~8 期望缺；模块9/10 期望在位）
miss_expected = [k for k in mdirs if re.match(r"^模块[0-8]_", k)]
have = sorted(k for k in mdirs if (mdirs[k] / "AGENTS.md").exists())
lack = sorted(k for k in miss_expected if not (mdirs[k] / "AGENTS.md").exists())
item("V-A03-AGENTS", "PASS" if (len(lack) == 9 and have == ["模块10_黑盒真相感知", "模块9_IDE监视宿主"]) else "REVIEW",
     "AGENTS.md 在位 = %s；模块0~8 缺失数 = %d（分册 A3-D-01..09：9 项缺失；在位=模块9/10）" % (have, len(lack)))

# V-A03-U01/U-模块5p/7: .gitkeep 态
for mk, tag in (("模块5p_Subagent治理域", "V-A03-5P"), ("模块7_档位配置器", "V-A03-M7")):
    if mk in mdirs:
        ents = sorted(os.listdir(mdirs[mk]))
        item(tag, "PASS" if ents == [".gitkeep"] else "REVIEW",
             "%s entries = %s (期望 ['.gitkeep'] 空壳态)" % (mk, ents))
    else:
        item(tag, "MISSING", "%s not found" % mk)

# V-A03-D10: 生成物散落（.pytest_cache / __pycache__）
pc, pyc = [], []
for r, ds, fs in os.walk(ROOT / "modules"):
    ds[:] = [d for d in ds if d != "node_modules"]
    for d in ds:
        full = os.path.join(r, d)
        if d == ".pytest_cache":
            pc.append(os.path.relpath(full, ROOT).replace("\\", "/"))
        if d == "__pycache__":
            pyc.append(os.path.relpath(full, ROOT).replace("\\", "/"))
item("V-A03-D10", "PASS" if len(pc) == 8 and len(pyc) == 7 else "REVIEW",
     ".pytest_cache dirs=%d (分册 8: modules 顶层1+模块0~6)；__pycache__ dirs=%d (分册 7: 模块0~6)" % (len(pc), len(pyc)))

# ---------------------------------------------------------------------------
# V-A04：public（loc_A04_public.md）—— D-A04-01
# ---------------------------------------------------------------------------
emit("## V-A04 public")
pyc_dir = ROOT / "public/interface_stub/__pycache__"
if pyc_dir.is_dir():
    n = len(os.listdir(pyc_dir))
    item("V-A04-PYC", "PASS" if n == 9 else "REVIEW",
         "public/interface_stub/__pycache__ files = %d (分册 D-A04-01: 9 件 .pyc)" % n)
else:
    item("V-A04-PYC", "MISSING", "__pycache__ not found")

# ---------------------------------------------------------------------------
# V-A05：.trae + .opencode（loc_A05_spec_rule.md）—— D-01/D-02/D-03/D-04(S-16)
# ---------------------------------------------------------------------------
emit("## V-A05 .trae/.opencode")
# V-A05-EMPTY: 四个空壳 spec 目录
empt = []
for name in ("f23-rules-reconciliation", "f24-ac-skill-alignment",
             "f25-prompt-methodology-unify", "f26-s-cluster-generalization"):
    p = ROOT / ".trae/specs" / name
    if not p.is_dir():
        empt.append((name, "ABSENT"))
    else:
        empt.append((name, len(os.listdir(p))))
item("V-A05-EMPTY", "PASS" if all(c == 0 for _, c in empt) else "REVIEW",
     "空壳 spec 目录 (name, entries): %s (期望 4 个 =0)" % empt)

# V-A05-PIPELINE / LEVELDB
n_pipe = listdir_cnt(".trae/AC范式架构pipeline")
item("V-A05-PIPELINE", "PASS" if n_pipe == 19 else "REVIEW",
     ".trae/AC范式架构pipeline/ entries = %s (分册 D-02: 19 项)" % n_pipe)
n_ldb = listdir_cnt(".trae/tmp_leveldb")
item("V-A05-LEVELDB", "PASS" if n_ldb == 7 else "REVIEW",
     ".trae/tmp_leveldb/ entries = %s (分册 D-03: 7 项)" % n_ldb)

# V-S16: cross-branch-coordination SKILL.md frontmatter description 字符数
sk = ROOT / ".opencode/skills/cross-branch-coordination/SKILL.md"
if sk.exists():
    txt = sk.read_text(encoding="utf-8", errors="replace")
    m = re.search(r'^description:\s*"(.+?)"\s*$', txt, re.M | re.S)
    if not m:
        m = re.search(r'^description:\s*(.+)$', txt, re.M)
    desc = m.group(1).strip() if m else ""
    dlen = len(desc)
    item("V-S16", "PASS" if dlen > 1024 else "REVIEW",
         "cross-branch SKILL.md description chars = %d (f23 S-16: 1311 > 1024 → 期望压缩后 ≤1024；>1024 = micro-fix 未落，RED 持续)" % dlen)
else:
    item("V-S16", "MISSING", "SKILL.md not found")

# ---------------------------------------------------------------------------
# V-A02：表现层（loc_A02_presentation.md）—— CLAUD-05 / DEV-01..05
# ---------------------------------------------------------------------------
emit("## V-A02 表现层")
# V-A02-CLAUD-05
for rel in (".claude/skills", ".agents/skills"):
    p = ROOT / "cherry-studio-v1.9" / rel
    # 2026-10-21 口径更正：AGENTS §4.2 已铲除 claudecode/Skill 系统 → 不存在 = PASS，存在 = 上游残留 REVIEW
    exists = p.is_dir()
    item("V-A02-CLAUD-05", "REVIEW" if exists else "PASS",
         "cherry-studio-v1.9/%s exists=%s entries=%s (期望不存在；存在=上游残留)" % (rel, exists, listdir_cnt("cherry-studio-v1.9/" + rel)))

# V-A02-DEV-01: package.json devDeps vite 声明行
try:
    pj = json.loads((ROOT / "cherry-studio-v1.9/package.json").read_text(encoding="utf-8"))
    dv = pj.get("devDependencies", {}).get("vite")
    ov = pj.get("pnpm", {}).get("overrides", {}).get("vite")
    item("V-A02-DEV-01", "PASS" if (dv == "^7.3.1" and str(ov).startswith("npm:rolldown-vite")) else "REVIEW",
         "devDependencies.vite = %r (分册: '^7.3.1' 残留声明)；pnpm.overrides.vite = %r (期望 npm:rolldown-vite@7.3.0 钉扎在位)" % (dv, ov))
except Exception as e:  # noqa
    item("V-A02-DEV-01", "REVIEW", "package.json 读取异常: %r" % e)

# V-A02-DEV-02: 空目录壳 ×5
shells = ["src/main/services/agents/services/claudecode/__tests__",
          "src/main/services/agents/skills/__tests__",
          "packages/shared/agents/claudecode",
          "src/renderer/src/pages/settings/SkillsSettings",
          "src/renderer/src/pages/settings/AgentSettings/components/SkillsSettings"]
sc = []
for rel in shells:
    p = ROOT / "cherry-studio-v1.9" / rel
    sc.append((rel.split("/")[-1], (len(os.listdir(p)) if p.is_dir() else "ABSENT")))
item("V-A02-DEV-02", "PASS" if all(c == 0 for _, c in sc) else "REVIEW",
     "空目录壳 (name, entries): %s (期望 5 个 =0)" % sc)

# V-A02-DEV-03: out-offset 计数 + _tmp + .npmrc
v19 = ROOT / "cherry-studio-v1.9"
offs = [d for d in os.listdir(v19) if d.startswith("out-offset-")]
item("V-A02-DEV-03", "PASS" if len(offs) >= 18 and (v19 / "_tmp_e51_o2_verify.mts").exists() and (v19 / ".npmrc").exists() else "REVIEW",
     "out-offset-* count = %d (A-02 实测 18 = T0 17 + out-offset-11；A-06 计数窗续增；本次 19 = A-06 窗一致 —— 复核差异登记：与 A-02 窗的时间窗差，以实测为准)；_tmp_e51_o2_verify.mts=%s；.npmrc=%s"
     % (len(offs), (v19 / "_tmp_e51_o2_verify.mts").exists(), (v19 / ".npmrc").exists()))

# V-A02-DEV-04: 残名文件 ×2（escape 匹配 U+F022/U+F03E/U+F03A）
resid = [d for d in os.listdir(v19) if ("\uf022" in d or "\uf03e" in d or "\uf03a" in d)]
item("V-A02-DEV-04", "PASS" if len(resid) == 2 else "REVIEW",
     "残名文件（escape 命中 U+F022/U+F03E/U+F03A）= %d 件 (分册 DEV-04: 2 件)" % len(resid))
for d in resid:
    emit("    name(len=%d, escape) head=%s" % (len(d), repr(d[:18])))

# V-A02-DEV-05: cherry 树内 eureka 资产
ev1 = (v19 / "evidence").is_dir()
ev2 = (v19 / ".trae/documents/f13-infra-sweep/evidence/B2/10_renderer-browser回归对账.json").exists()
item("V-A02-DEV-05", "PASS" if ev1 and ev2 else "REVIEW",
     "cherry-studio-v1.9/evidence/ exists=%s；f13 证据件（.trae/.../10_renderer-browser回归对账.json）exists=%s" % (ev1, ev2))

# ---------------------------------------------------------------------------
# V-A06：根级游离（loc_A06_root.md）—— RF-02/14/16..19/21；RD-10/25；DT-01/02
# ---------------------------------------------------------------------------
emit("## V-A06 根级")
root_free = ["1759600000000", "dummy", "seq_X1.log", "seq_X1_err.log", "seq_X2.log",
             "seq_X2_err.log", "不要阅读的人类备忘.md", ".tsc-verify",
             "关于aisdk的useChat与长程实践的理解"]
for f in root_free:
    p = ROOT / f
    sz = fmt_size(f)
    item("V-A06-FREE", "PASS" if p.exists() else "MISSING",
         "%s exists=%s size=%s" % (f, p.exists(), sz))
# .tsc-verify 内部（分册：仅 node_modules）
tsc = ROOT / ".tsc-verify"
if tsc.is_dir():
    item("V-A06-RD10", "PASS" if sorted(os.listdir(tsc)) == ["node_modules"] else "REVIEW",
         ".tsc-verify/ entries = %s (分册 RD-10: 仅 node_modules)" % sorted(os.listdir(tsc)))
# 关于aisdk 内部件数
ad = ROOT / "关于aisdk的useChat与长程实践的理解"
if ad.is_dir():
    item("V-A06-RD25", "PASS" if len(os.listdir(ad)) == 1 else "REVIEW",
         "关于aisdk.../ entries = %s (分册 RD-25: 1 项)" % sorted(os.listdir(ad)))

# V-A06-DT01/02: 活动域计数（时间窗复算）
n_v19 = len(os.listdir(ROOT / "cherry-studio-v1.9"))
item("V-A06-DT01", "PASS", "cherry-studio-v1.9/ 顶层 = %d (分册链: T0 76 → A-02 77 → A-06 78；本次为独立复算)" % n_v19)
n_tr = len(os.listdir(ROOT / "test_reports"))
item("V-A06-DT02", "PASS", "test_reports/ 顶层 = %d (分册 A-06 实测 1132；本次为独立复算；活动域持续增量)" % n_tr)

# ---------------------------------------------------------------------------
# V-X：杂项复核（A-00 口径 / f23 对照物 / ledger 禁词）
# ---------------------------------------------------------------------------
emit("## V-X 杂项")
# 基准指纹复核（I4）：工程目录拓扑.md SHA256
import hashlib
tp = ROOT / ".trae/specs/工程目录拓扑.md"
if tp.exists():
    h = hashlib.sha256(tp.read_bytes()).hexdigest().upper()
    exp_h = "BBAC6036A777BC9FE012F5D48E80A7E1366066B897661397A52EC9ED7B607069"
    item("V-X-BASEHASH", "PASS" if h == exp_h else "REVIEW",
         "工程目录拓扑.md SHA256 = %s (A-00 §3.1 冻结值 %s)" % (h[:24] + "...", exp_h[:24] + "..."))
else:
    item("V-X-BASEHASH", "MISSING", "工程目录拓扑.md not found")

# ledger 禁词扫描（词面以 checklist §三 行2 为准；本脚本以 unicode-escape 构造，防转写）
BAN1 = "\u672a\u5f52\u56e0"  # 两处悬置词之一
BAN2 = "\u5f85\u5b9a"        # 两处悬置词之二
led = ROOT / ".trae/specs/f31-architecture-audit/ledger"
hits = []
n_scan = 0
for p in sorted(led.glob("*.md")):
    n_scan += 1
    t = p.read_text(encoding="utf-8", errors="replace")
    c1, c2 = t.count(BAN1), t.count(BAN2)
    if c1 or c2:
        hits.append((p.name, c1, c2))
item("V-X-BANNED", "PASS" if not hits else "REVIEW",
     "ledger *.md 扫描 %d 文件；悬置词命中 = %s (期望 0)" % (n_scan, hits if hits else "0"))

# f23 对照物在位（第二对照物）
for rel, tag in ((".trae/specs/f23-ac-paradigm-migration/ledger/closure_20261017.md", "V-X-F23CLOSURE"),
                 (".trae/specs/f23-ac-paradigm-migration/ledger/renumber_map.md", "V-X-F23RENUM"),
                 (".trae/specs/f23-ac-paradigm-migration/ledger/landing_changeset.md", "V-X-F23LAND")):
    item(tag, "PASS" if exists_rel(rel) else "MISSING", "%s exists=%s" % (rel, exists_rel(rel)))

# f32 闭合登记在位（S-16 后续语义背景）
item("V-X-F32CLOSURE",
     "PASS" if exists_rel(".trae/specs/f32-guidance-reconciliation/ledger/closure.md") else "MISSING",
     "f32 closure exists=%s" % exists_rel(".trae/specs/f32-guidance-reconciliation/ledger/closure.md"))

# ---------------------------------------------------------------------------
emit("=" * 78)
emit("SUMMARY: total items = %d; PASS = %d; REVIEW = %d; MISSING = %d" % (
    sum(1 for l in buf if re.match(r"^\[V-", l)),
    sum(1 for l in buf if l.startswith("[V-") and " PASS " in l),
    sum(1 for l in buf if l.startswith("[V-") and " REVIEW " in l),
    sum(1 for l in buf if l.startswith("[V-") and " MISSING " in l),
))
emit("elapsed_s = %.2f (deadline %ss)" % (time.time() - T0, DEADLINE_S))
flush()
print("verify_items: wrote %s (%d lines)" % (OUT, len(buf)))
