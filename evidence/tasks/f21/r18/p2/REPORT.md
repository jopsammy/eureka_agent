# F21 R18 lane P2 报告：工程 git 化（git init + .gitignore）使 rg 原生 ignore 生效

- 日期：2026-10-12（本机时间，02:2x~02:52）
- lane：P2 = 行为实验先行 + 最小落盘（`.git` + 根 `.gitignore` 两件）；**未 add / 未 commit**；未触碰/重启 dev、核、桥进程
- 被测：rg `C:\Users\jopsa\.cache\opencode\bin\rg.exe` v15.1.0（SHA256 `DECDD4992F3F1B9A5EF9898F1B40AB16886D579D6516B4EFD3D5EAA19364E408`，与 D1 标定一致）；git 2.52.0.windows.1
- 并发声明：本批期间 dev-default 栈在场（核 4096 / vite 5173 / CDP 9333 / api 23334，PID 36412/36620/23296）且**全程未动**；并行 lane 活动中（`opencode/packages/core/src/ripgrep.ts` 于 02:39 被他 lane 修改为 skip 容错版；test_reports 在 before 期内 +158 files）

---

## 一、结论先行

1. **落盘**：`git -c init.defaultBranch=main init`（无 add/commit；`.git/` 无 index 文件）+ 根 `.gitignore`（**仅 3 条根锚定规则**；SHA256 `A79768840F85E52839231BE567226786E84C530ACB0F1822248511493729A9BB`）。
2. **复测（同 co-load 窗口对照）**：全仓同参 grep（核同参 + `-c --stats`，pattern=资本论）**191.765s → 7.744s（24.8×）**；`files searched` **556,472 → 47,169（-91.5%）**；`bytes searched` **24.37GB → 1.80GB（-92.6%）**；solo 锚（n2 123.5s）折算 ⇒ **≥15.9× 级**；目标 ≤30s 超额达成。
3. **命中检查（防排过头）**：根扫 forbidden（三分域）计数 460,263 → **0**；根扫 token 复寻 774 命中、**forbidden 命中 0**、四域 token（opencode/`.trae`/modules/cherry19）全命中；modules 46,000→**470**、`.opencode` 3,821→**151** 系其**自身 .gitignore 原生激活**（非本文件规则）；opencode 6,348 / vscode 17,146 / cherry-studio 7,628 / cherry19 3,343→3,345（+2 他 lane 新增）**不变** ⇒ 嵌套参考仓零误伤。
4. **显式路径语义（real root 实证）**：显式目录**不被拦**（`test_reports`=370,907、`.eureka-self-iteration`=44,830、`sandbox`=14,522）；显式文件**不被拦**（test_reports 内文件 rc=0）；与合成矩阵一致 ⇒ **证据域检索仍可用**（全量、无内部剪枝；内部嵌套 stray `.gitignore` 亦按原生语义生效，故显式枚举数略降）。
5. **即时生效**：rg 每次调用全新 spawn（`ripgrep.ts` L171 `process.spawn(..., { cwd: input.cwd })`，零索引/零缓存）⇒ 无需重启任何进程；直调同参实测已生效；dev 栈 PID 全程未变。

---

## 二、合成实验矩阵（`scripts/exp_synth.py` / `exp_synth2.py`；tmp 已清）

| # | 实验 | 结果 | 结论 |
|---|---|---|---|
| ① | 非 git + .gitignore → 根扫 | 6 files（data/ 照扫） | 非 git 下 .gitignore 惰性（基线） |
| ①' | git init 后 → 根扫 | 3 files（data/ 被剪）；`--debug` 实锤 `ignoring .\data: IgnoreMatch(Gitignore(original:"data/"))` | git 仓检测生效；**器械自检 ✓** |
| ② | 显式目录（被 ignore 的 dir 本身 / 其子目录 / 绝对路径） | **不被拦**（3 files searched、3 命中） | 显式根不被"自身被 ignore"剪枝 |
| ③ | 显式文件（相对/绝对/自身被直接规则命中） | **不被拦**（1 file searched、1 命中） | 显式文件照常搜 |
| ④ | 嵌套 git 仓（外 git 内含内 git） | 外层规则**不渗入**嵌套仓（`internal/secret.txt` 未被外层剪）；内仓自有 `skip/` 规则在外部遍历时照常生效 | 仓边界成立 |
| ⑤ | `--no-ignore` | 可用（逃生） | 审计通道 |
| ⑥ | 显式目录根之**内部**规则 | 显式 `internal` 时其内部 `skip/` 仍被剪 | 显式只绕过"根自身被剪" |

**红先证（两跑制）**：R1（A_files 6 vs B_files 3）、R2（显式目录 3 命中）、R3（显式文件 1 命中）、Q1~Q5 → RED=反事实断言如期 `AssertionError` + GREEN=PASS，全部 `ok:true`。

**器械自检案例（登记）**：③ 首跑因**解析器 bug**（单文件参数时 `-c` 输出裸数字、无 `path:` 前缀）误报"显式文件被拦"；红先证 R3 红侧"未红"暴露异常 → 修正解析后复核为"不被拦"。教训 = 单文件 `-c` 解析需单独处理（见 `results/synth*.json`）。

---

## 三、real-root before / after 全表

### 3.1 R1 计时（同参：`--no-config --no-messages --stats -c --hidden --glob=!**/.git/** -- 资本论 .`）

| 侧 | wall | files searched | bytes searched | seconds spent searching | matches | 窗口 |
|---|---|---|---|---|---|---|
| before（02:42~02:46） | **191.765s** | 556,472 | 24.37GB | 721.10 | 1,963 | co-load（node=7/electron=6/python=2~3） |
| after（02:49） | **7.744s** | 47,169 | 1.80GB | 29.20 | 6 | 同机（rg=0 起跑） |
| solo 锚（n2，R16） | 123.5s | 555,643 | 23.66GB | — | — | 更轻 |

### 3.2 顶层分域（R2 `--files --hidden`，before 复算 556,633 → after 47,169）

| 域 | before | after | Δ 说明 |
|---|---|---|---|
| test_reports | 397,013 | **0** | 根规则剪除 |
| .eureka-self-iteration | 45,058 | **0** | 根规则 |
| sandbox | 18,192 | **0** | 根规则 |
| modules | 46,000 | **470** | 自身 .gitignore 原生激活（node_modules 45,388 / dist 58 / pytest 23 被剪） |
| .opencode | 3,821 | **151** | 自身 .gitignore 原生激活（node_modules 3,667） |
| opencode | 6,348 | 6,348 | 嵌套仓不变 ✓ |
| vscode | 17,146 | 17,146 | 不变 ✓ |
| cherry-studio / cherry-studio-v1.9 | 7,628 / 3,343 | 7,628 / 3,345 | 不变（+2 = 他 lane 新增测试） |
| 工程预思考/资料 frameworks | 6,988 | 6,988 | 第三方 .gitignore 激活实测零效果 |
| .trae | 4,186 | 4,187 | +1 = 本批变更档 |
| tests | 46 | 41 | tests/.pytest_cache 的 `*` 规则原生激活 |
| 其余 | — | 不变 | .dbg 13 / .tsc-verify 6 / public 45 / .anchors 80 等全部保留可搜 |

### 3.3 显式路径语义矩阵（real root）

| 命令 | before | after | 判读 |
|---|---|---|---|
| `--files test_reports` | 396,855 | **370,907** | 不被拦；内部 stray .gitignore 原生生效（-25,948） |
| `--files .eureka-self-iteration` | 45,058 | 44,830 | 同上（-228） |
| `--files sandbox` | 18,192 | 14,522 | 同上（-3,670） |
| `--files opencode` | 6,348 | 6,348 | 不变 |
| 显式文件 `…/f21/r16/n2/REPORT.md` | rc=0 命中 | rc=0 命中 | 不被拦 ✓ |
| `git check-ignore -v` | — | `test_reports/…` 命中 `.gitignore:10`；modules 源文件与 .trae 文档 rc=1 | git 侧与 rg 侧一致 |

---

## 四、副作用登记

1. **IDE git 感知（潜在、未直接实测）**：Trae/VSCode 系将检测到工程为 git 仓（搜索默认忽略 .gitignore 生效、可能触发 git 状态计算）——本批未运行任何 git 状态/提交；无功能回归观察。
2. **核默认搜索面变化**：grep/glob 默认全仓结果不再含三分域；显式 path 不受影响；如内容仅存在于数据域，默认搜索将不命中（设计取舍，逃生=显式 path/Read）。
3. **其他 lane 口径**：并行支线的 rg 计时/计数基线自本批起改变（本批数字可作为其对照）。
4. **原生附带激活**：modules/.opencode/tests(.pytest_cache)/frameworks 内既有 .gitignore 由惰性转生效（§3.2 Δ 均解释完毕）。
5. **进程零动**：dev/kernel/bridge 未重启未杀；rg 调用为只读独立进程。

---

## 五、红先证（落盘后判据，`verify_after.py`）

A（files_searched<before 且 <100k）/ B（forbidden==0）/ C（显式目录不被拦）/ D（token 命中>0 且 forbidden==0）——RED 全部如期 `AssertionError`、GREEN 全部 PASS，四项 `ok:true`（`results/red_first_after.json`）。

---

## 六、未竟 / 边界（如实登记）

1. co-load 因子未精确标定（before 191.8s vs solo 锚 123.5s ≈ 1.55×；after 7.7s 亦为 co-load 值，solo 或更快）。
2. before 期内并行 lane 持续写入（R2 556,475→556,633，+158），before/after 非完全同 fs 快照；对结构结论无影响。
3. `.gitignore` 规则只覆盖 3 数据域；散点 node_modules（`.tsc-verify` 6 files、`.trae/tmp_leveldb` 等 ~4K files）与 `.dbg`(13) 明确**保留**（最小语义；收益可忽略）。
4. glob 面（`--files` 无 `--hidden`）抽测：md 可见 2,362 files（同步收窄；未做 before 对照）。
5. IDE 实际行为（Trae/VSCode 的 gitignore 感知）未实测——需人类视角观察，属"机器不可替代部分"。

## 七、证据路径

- 脚本：`scripts/exp_synth.py` `exp_synth2.py` `exp_real.py` `fix_before.py` `verify_after.py`（全部无窗旗标 + deadline）
- 结果：`results/synth.json` `synth2.json` `real_before.json` `real_after.json` `red_first_after.json`（含完整命令行与逐跑记录）
- 原始输出：`out/real_{before,after}_R1.txt` `out/synth_b_debug_files.log` `out/synth_b_e4_debug.log`
- 变更档：`.trae/documents/20261012_模块0_R18工程git化与ignore语境.md`

## 八、回退

```
Remove-Item -Recurse -Force D:\eureka_agent\.git
Remove-Item -Force D:\eureka_agent\.gitignore
```

（无 add/commit、无数据变更；两件删除即还原非 git 态。）

> **报告终**。
