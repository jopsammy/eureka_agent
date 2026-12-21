# f23 · B1 收口作业 · CO-2 · 验证批次（VB-R / VB-S）复算记录

> 日期：2026-10-16 ｜ 执行：主线（非 subagent）｜ 批次：B1 判定批完成后 · 验证批次 CO-2（按路合并：VB-R = rules 双本；VB-S = skills 现状合规）
> 输入：`ledger/rules_diff_ledger.md`（R-00 登记值）＋ `checklist.md` §二/§三（闭合信号与复算命令）＋ 各 verdict「复算方式」节（对齐其声称）
> 边界：只读对象 = `.trae/rules/**`、`.opencode/rules/**`、`.opencode/skills/**`（scan 只读）；唯一写入 = 本文件；未跑 node；未触碰 `public/**`、根 `AGENTS.md`、`modules/**`、`.eureka/**`。

---

## 〇、器械自检（观测动作发生性断言）

| 自检项 | 结果 |
|---|---|
| rules 双本文件存在数 | **9/9 对**（= 18/18 文件：`.trae` 侧 9 + `.opencode` 侧 9，无缺）✔ 观测对象确实存在 |
| skill 目录枚举数 | `.opencode/skills` 共 **29 目录**；S-01..S-18 对象集 = **18 AC / 18 在位 / 0 缺失**（非 AC 11 目录相邻在位）✔ 观测动作确实发生 |
| scan 实际执行且输出非空 | **18/18** scan 均产出非空输出（含 `RESULT:` 行）；EXIT = 0 ×17 / EXIT = 1 ×1（S-16 = RED，符合判据语义）✔ |

---

## 一、VB-R（rules 双本 · 9 对）

### 1.1 结果表（Compare-Object + sha256 前 12 位）

| # | 对象 | Compare-Object 结果 | sha256 前12位（trae ｜ opencode） | 与 R-00 登记一致? |
|---|---|---|---|---|
| 1 | rules-0 | **DIFF**（diff-entries=83） | `01A9ADFCB6EB` ｜ `3145F7F47868` | ✔（R-00：DIFF / 同值） |
| 2 | rules-1 | **DIFF**（diff-entries=2） | `30F74BB32919` ｜ `8E5B0109B10D` | ✔（R-00：DIFF / 同值） |
| 3 | rules-2 | **SAME**（无差异条目） | `3D90CD16DBB8` ｜ `3D90CD16DBB8` | ✔（R-00：SAME / 同值） |
| 4 | rules-3 | **SAME**（无差异条目） | `658870F14AD9` ｜ `658870F14AD9` | ✔（R-00：SAME / 同值） |
| 5 | rules-4 | **SAME**（无差异条目） | `718E0B1CA755` ｜ `718E0B1CA755` | ✔（R-00：SAME / 同值） |
| 6 | rules-5 | **DIFF**（diff-entries=6） | `36B78A232D3D` ｜ `F6A9BA42195A` | ✔（R-00：DIFF / 同值） |
| 7 | rules-6 | **SAME**（无差异条目） | `7D3DC8AA71A5` ｜ `7D3DC8AA71A5` | ✔（R-00：SAME / 同值） |
| 8 | rules-7 | **DIFF**（diff-entries=137） | `DAADFBA88BFC` ｜ `9DD530ADC890` | ✔（R-00：DIFF / 同值） |
| 9 | rules-8 | **SAME**（无差异条目） | `EF92DF10E337` ｜ `EF92DF10E337` | ✔（R-00：SAME / 同值） |

> diff-entries = `Compare-Object` 输出条目数（双侧合并计；纯改行对 = 2 条目/行，含增删对则更多）。**汇总：DIFF 4 对 = rules-0/1/5/7；SAME 5 对 = rules-2/3/4/6/8 —— 与 R-00 §二 登记 9/9 一致。**

### 1.2 辅助旁证（字节 / 行数 / 编码 —— 对齐 R-00 §六 文件级登记）

18 文件实测 `bytes / LF-lines / CR / BOM` 与 R-00 §六 逐项全同：`CR=0`、`BOM=False` 全数成立（无行尾/编码类排版差异）；DIFF 对结构差（rules-0 = 26549→26502 B / 477→476 行；rules-1 = 2756→2749 B；rules-5 = 9201→9180 B；rules-7 = 7503→7412 B / 226→223 行）与登记一致。

---

## 二、VB-S（skills 现状合规 · 18 对象）

### 2.1 结果表（port_check.py scan · 单侧断言）

| # | WP | 对象（`.opencode/skills/<name>`） | scan RESULT | 与预期一致? |
|---|---|---|---|---|
| 1 | S-01 | s0101-requirement-closure-structuring | GREEN (0 hard, 0 soft, 0 waived) | ✔ |
| 2 | S-02 | s0102-generating-multiple-schemes | GREEN (0 hard, 0 soft, 0 waived) | ✔ |
| 3 | S-03 | s0103-merging-schemes | GREEN (0 hard, 0 soft, 0 waived) | ✔ |
| 4 | S-04 | s0201-generating-global-contracts | GREEN (0 hard, 0 soft, 0 waived) | ✔ |
| 5 | S-05 | s0202-generating-stable-mocks | GREEN (0 hard, 0 soft, 0 waived) | ✔ |
| 6 | S-06 | s0203-topology-based-module-splitting | GREEN (0 hard, 0 soft, 0 waived) | ✔ |
| 7 | S-07 | s0301-generating-agent-rules | GREEN (0 hard, 0 soft, 0 waived) | ✔ |
| 8 | S-08 | s0401-safe-file-writing | GREEN (0 hard, 0 soft, 0 waived) | ✔ |
| 9 | S-09 | s0402-frontend-triple-gate | GREEN (0 hard, 0 soft, 0 waived) | ✔ |
| 10 | S-10 | s0601-adapting-contract-changes | GREEN (0 hard, 0 soft, 0 waived) | ✔ |
| 11 | S-11 | s0602-scanning-technical-debt | GREEN (0 hard, 0 soft, 0 waived) | ✔ |
| 12 | S-12 | popper-sword | GREEN (0 hard, 0 soft, 0 waived) | ✔ |
| 13 | S-13 | popper-sword-agent | GREEN (0 hard, 0 soft, 0 waived) | ✔ |
| 14 | S-14 | popper-sword-coding | GREEN (0 hard, 0 soft, 0 waived) | ✔ |
| 15 | S-15 | anchor-purification | GREEN (0 hard, 0 soft, 0 waived) | ✔（files scanned: 11 text / 1 SKILL.md） |
| 16 | S-16 | cross-branch-coordination | **RED (1 hard, 0 soft, 0 waived)** | ✔（已登记缺陷，天然红侧；详情 §三） |
| 17 | S-17 | acp-skill-creator-6-1 | GREEN (0 hard, **21 soft**, 0 waived) | ✔（与 S-17 verdict 声称逐字一致） |
| 18 | S-18 | trae-to-opencode-migration | GREEN (0 hard, 0 soft, 0 waived)；[豁免] 6 file(s) | ✔（与 S-18 verdict 声称一致：0/0/0 + [OK] frontmatter + 6 文件豁免） |

> 汇总：**GREEN 17 / RED 1（S-16）——与预期（S-16 唯一 RED、其余 17 GREEN）18/18 一致。** EXIT 码：S-16 = 1，其余 17 = 0。

### 2.2 frontmatter `name` 正则合规（`^[a-z0-9]+(-[a-z0-9]+)*$`）

18/18 逐一对 `SKILL.md` 头部（frontmatter，`name:` 位于各行第 2 行）实测：**regex_ok = True ×18；name == 目录名 = True ×18**。无违规项。

---

## 三、红绿对照记录（红先证）

### 3.1 RED 侧（S-16 · scan 判据可红 · 真红记录）

命令：`python "d:\eureka_agent\.opencode\skills\trae-to-opencode-migration\scripts\port_check.py" scan "d:\eureka_agent\.opencode\skills\cross-branch-coordination"`

输出原文（EXIT=1）：

```
== scan: d:\eureka_agent\.opencode\skills\cross-branch-coordination ==
[FAIL][frontmatter] description 超长（1311 > 1024） @ SKILL.md:- | 
[豁免] 0 file(s)
files scanned: 9 text / 1 SKILL.md
RESULT: RED (1 hard, 0 soft, 0 waived)
```

→ 与 verdict_S-16 §一-③ 声称（RED 1 hard；description 1311 > 1024；9 text / 1 SKILL.md）**逐字一致**。

### 3.2 反事实断言记录（两跑对照 · 断言不成立 = 对照成功）

**① 反事实 1（GREEN 对象 s0601，断言「必须 RED」→ 期望不成立）**：

```
observed: RESULT: GREEN (0 hard, 0 soft, 0 waived)
ASSERT_FAILS (as expected): claim='s0601 scan must be RED'
  -> observed='RESULT: GREEN (0 hard, 0 soft, 0 waived)'
  -> counterfactual falsified, judgement has discriminating power
```

**② 反事实 2（反向 · RED 对象 S-16，断言「必须 GREEN」→ 期望不成立）**：

```
observed: RESULT: RED (1 hard, 0 soft, 0 waived)
ASSERT_FAILS (as expected): claim='cross-branch-coordination scan must be GREEN'
  -> observed='RESULT: RED (1 hard, 0 soft, 0 waived)'
  -> counterfactual falsified (RED side confirmed)
```

→ 双侧反事实均如实不成立：scan 判据对 RED / GREEN **双向有区分力**（非恒真、非恒假）。

### 3.3 GREEN 侧结论

其余 **17/17 对象全部 GREEN**（见 §2.1；其中 S-17 携带 21 soft、S-18 携带 6 文件豁免，均为各自 verdict 已登记的形态，不改变 GREEN 判定）。

---

## 四、与 verdict 声称的一致性结论（逐项）

| 声称方 | 声称内容 | 本次独立复算结论 |
|---|---|---|
| **R-00**（ledger §二/§六） | DIFF 4 对 = rules-0/1/5/7；SAME 5 对 = rules-2/3/4/6/8；sha256 前 12 位逐对登记；字节/行数 §六 全量 | ✅ **证实**：9/9 对判定与 sha256 全同；§六 字节/LF 行数/CR=0/BOM=False 逐项全同 |
| **R-01..R-09**（9 条 verdict） | 各本现状复算基线 = R-00；处置为判定性结论（如 R-01 = D2 改写 trae rules-0；落地挂 V-f23-4 后执行） | ✅ **无冲突**：现状与「尚未落地」一致（DIFF 对仍 DIFF、SAME 对仍 SAME）；落地动作不在本批范围 |
| **S-01..S-15**（15 条 verdict） | 各对象 scan = GREEN（0 hard / 0 soft / 0 waived；frontmatter 合规） | ✅ **证实**：15/15 GREEN 0/0/0 |
| **S-16** | scan = RED（1 hard；`description 超长（1311 > 1024）`；token 残留 0） | ✅ **逐字证实**：RED 1 hard / 0 soft；FAIL 文本与计数一致 |
| **S-17** | scan = GREEN（0 hard / 21 soft / 0 waived） | ✅ **逐字证实**：GREEN；soft = 21 |
| **S-18** | scan = GREEN（0/0/0）+ [OK] frontmatter + [豁免] 6 files；仅 scan（无 trae 源） | ✅ **证实**：0/0/0；豁免清单 6 文件（evals/trigger-evals.json、references/mapping-table.md、references/update-mode-protocol.md、scripts/port_check.py、skill-canvas.md 等） |
| **多 verdict 声称**（S-01/02/05/12 等） | frontmatter `name` 合乎正则、与目录名一致 | ✅ **证实**：18/18 regex_ok=True + dir_match=True |

> 反向覆盖：R 路 9 条 + S 路 18 条 = 27 条声称，全部获得独立复算对账；**未发现任何与声称相矛盾项（0 冲突）**。

---

## 五、复算命令原文（可复跑）与执行日期

**执行日期：2026-10-16**（工作目录 `d:\eureka_agent`；PowerShell 5.1；`python` 直调 port_check.py，未跑 node）。

```powershell
# ── 器械自检 ──
$pairs=0; foreach ($i in 0..8) { if((Test-Path -LiteralPath "d:\eureka_agent\.trae\rules\rules-$i.md") -and (Test-Path -LiteralPath "d:\eureka_agent\.opencode\rules\rules-$i.md")){$pairs++} }; "pairs_present=$pairs / 9"
(Get-ChildItem -LiteralPath "d:\eureka_agent\.opencode\skills" -Directory).Count   # 期望 29

# ── VB-R ①：双本一致性（checklist §三 规范命令） ──
0..8 | ForEach-Object { $n=$_; $a=".trae/rules/rules-$n.md"; $b=".opencode/rules/rules-$n.md"; $d=Compare-Object (Get-Content $a) (Get-Content $b); if($d){"rules-$n DIFF (diff-entries=$($d.Count))"}else{"rules-$n SAME"} }

# ── VB-R ②：sha256 前 12 位（R-00 §二 同口径） ──
foreach ($i in 0..8) { $f = "rules-$i.md"; $a = (Get-FileHash -LiteralPath "d:\eureka_agent\.trae\rules\$f" -Algorithm SHA256).Hash.Substring(0,12); $b = (Get-FileHash -LiteralPath "d:\eureka_agent\.opencode\rules\$f" -Algorithm SHA256).Hash.Substring(0,12); $v = $(if ($a -eq $b) { "SAME" } else { "DIFF" }); "$f|$v|trae=$a|opencode=$b" }

# ── VB-R ③：Python hashlib 独立复算（第二实现） ──
$code = @'
import hashlib
for n in range(9):
    t = open("d:/eureka_agent/.trae/rules/rules-%d.md" % n, "rb").read()
    o = open("d:/eureka_agent/.opencode/rules/rules-%d.md" % n, "rb").read()
    print("rules-%d|trae=%s|opencode=%s" % (n, hashlib.sha256(t).hexdigest()[:12].upper(), hashlib.sha256(o).hexdigest()[:12].upper()))
'@
$code | python -

# ── VB-R ④：字节/行数/编码旁证（对齐 R-00 §六） ──
$code = @'
for n in range(9):
    for side, base in (("trae", "d:/eureka_agent/.trae/rules"), ("opencode", "d:/eureka_agent/.opencode/rules")):
        p = "%s/rules-%d.md" % (base, n)
        b = open(p, "rb").read()
        print("rules-%d|%s|bytes=%d|lines=%d|CR=%d|BOM=%s" % (n, side, len(b), b.count(b"\n"), b.count(b"\r"), b.startswith(b"\xef\xbb\xbf")))
'@
$code | python -

# ── VB-S ①：逐对象 scan（checklist §二 2.2 规范命令；18 次） ──
python "d:\eureka_agent\.opencode\skills\trae-to-opencode-migration\scripts\port_check.py" scan "d:\eureka_agent\.opencode\skills\<name>"
#    batch 运行（9+9 两批）：
#    $skills=@('s0101-requirement-closure-structuring',...,'s0402-frontend-triple-gate'); foreach($s in $skills){ "=== $s ==="; python "d:\eureka_agent\.opencode\skills\trae-to-opencode-migration\scripts\port_check.py" scan "d:\eureka_agent\.opencode\skills\$s"; "EXIT=$LASTEXITCODE" }

# ── VB-S ②：frontmatter name 正则（^[a-z0-9]+(-[a-z0-9]+)*$） ──
$re = '^[a-z0-9]+(-[a-z0-9]+)*$'
foreach($s in $skills){ $p="d:\eureka_agent\.opencode\skills\$s\SKILL.md"; $lines=Get-Content -LiteralPath $p -Encoding UTF8 -TotalCount 15; $found=$null; for($i=0;$i -lt $lines.Count;$i++){ if($lines[$i] -match '^name:\s*(.+)\s*$'){ $found=$Matches[1].Trim(); break } }; "$s|name=$found|regex_ok=$([bool]($found -match $re))|dir_match=$($found -eq $s)" }

# ── 红绿对照：反事实断言（两跑） ──
$out = python "d:\eureka_agent\.opencode\skills\trae-to-opencode-migration\scripts\port_check.py" scan "d:\eureka_agent\.opencode\skills\s0601-adapting-contract-changes"
$res = ($out | Where-Object { $_ -match '^RESULT:' }); "observed: $res"
if ($res -match 'RED') { "ASSERT_HOLDS: s0601 must be RED" } else { "ASSERT_FAILS (as expected)" }

$out = python "d:\eureka_agent\.opencode\skills\trae-to-opencode-migration\scripts\port_check.py" scan "d:\eureka_agent\.opencode\skills\cross-branch-coordination"
$res = ($out | Where-Object { $_ -match '^RESULT:' }); "observed: $res"
if ($res -match 'GREEN') { "ASSERT_HOLDS: S-16 must be GREEN" } else { "ASSERT_FAILS (as expected)" }
```

---

## 六、结论摘要

1. **VB-R：9/9 对与 R-00 登记一致**（Compare-Object 判定 4 DIFF / 5 SAME 全同；sha256 前 12 位 18/18 全同；字节/行数旁证全同）——R-00 登记**经独立复算坐实**。
2. **VB-S：18/18 与预期一致**（GREEN 17 / RED 1〔S-16〕）；frontmatter name 正则 18/18 合规。
3. **红绿对照成立**：S-16 真红（1 hard，1311>1024）＋ s0601 反事实断言如实不成立＋反向反事实（S-16 断言 GREEN）不成立 → scan 判据双向有区分力（非恒真/非恒假）。
4. **与 27 条 verdict 声称 0 冲突**——全部声称获独立对账证实或（R 路落地类）与未落地现状无矛盾。
