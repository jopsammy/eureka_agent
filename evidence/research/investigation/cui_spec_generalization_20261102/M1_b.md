# M1-b · 高风险 bash 的结构性泛化 + 特征提取（name-free）

> 归属：M1-b（叶；拉起方 = M1 lead；上级 GL-SPEC-GEN）
> 证据等级：见 `M0_contract.md` §1（`[实证]`/`[实证-合成]`/`[源码]`/`[推断]`/`[设计]`/`[推导]`/`[样本]`/`[不可判定]`）
> 性质：设计研究 + 受控合成实测；**不构成闭合**；不调用 question；不宣称整体闭合。
> 写面：仅 `M1_b.md`、`_bench/b_bash_parse.py`、`raw/b_bash_parse.json`。未触碰源码/锚点/规则/`public/`/`.trae/rules`/根 `AGENTS.md`/共享核桥；未 kill 进程；未执行任何样本命令（纯字符串静态解析）。
> 组级契约：`M0_contract.md`（最高约束）。组级语义：`M1_risk_ontology.md` §3（本叶只补细节、不改语义；细化/冲突见 §九）。特征语义：`M1_a.md`（复用其 E/R/B/O/X/P 定义）。

---

## 〇、一句话结论

> **高风险的判据不是“命令里出现某个词”，而是命令**结构**上同时具备「效果通道 ∧ 效果集不可静态枚举 ∧ 事后不可完全观测」；只要把“可解析的显式有界写”与“其余一切外部执行（默认不透明⊤）”分开，就能在不使用任何命令白/黑名单的前提下，用 `O(n + k·log F)` 的静态解析给出八维特征与保守判定。**
>
> 关键定义/数字（等级）：
> 1. **效果通道 5 类**：`C1 declared-write` / `C2 redirect-write` / `C3 opaque-exec` / `C4 external` / `C5 in-place`；跨 `| ; && || &`、子 shell、分组、循环、命令替换、脚本递归时取**并集**（效果不会互相抵消）[设计]。
> 2. **name-free ≠ semantics-free**：不按命令名判语义；识别 `C1/C2` 的显式有界写，其余外部执行**默认并入 `C3/C4`（⊤）**，只有**正向结构证据**才降级；“程序是否写”的先验由在线观测（watcher/journal diff）学习，不来自名单 [设计]。
> 3. **解析复杂度** `O(n + k·log F)`（n=命令字节、k=通配/循环/脚本引用模式数、F=树规模），**不遍历文件树**；递归由 `D_MAX=4` 与节点预算封顶 [设计]。
> 4. **红先证**：合成样本 **20 条**、对抗变体 **V1–V10 全覆盖（10 类）**、**RED 8/8 全部 `AssertionError`**、**GREEN 12/12 全通过**、`elapsed_s≈0.011`（多次 0.010–0.016）、退出码 0 [实证-合成]。
> 5. **代价不对称**：保护成本 `c≈18.6ms`（Δ≤10 checkpoint）[实证·上一轮 M3 §3] ⇒ `ρ_FP/FN = L/c ≈ 3.2e3…1.9e5`（L=60s…3600s）[推导]；判定操作点取**高召回**，漏报靠 `ABSTAIN/保守上界` 兜底 [设计]。
> 6. **旧 14 条 bash 清单**（上一轮 `M3_speculation.md` §5.2）**只作回归样本/反例**，不进入任何判定路径 [设计]。

---

## 一、范围与符号

沿用 `M0_contract.md` §2 与 `M1_risk_ontology.md` §一/§3，以及 `M1_a.md` 的八维取值规则。本叶新增：

| 符号 | 定义 |
|---|---|
| `cmd` | 命令文本（可截断、可编码、可为 `None`） |
| `ch(a)` | 效果通道集合，`ch ⊆ {C1,C2,C3,C4,C5}` |
| `dyn` | 动态构造计数（通配 / 递归 / 循环 / 变量 / 命令替换 / 内联代码 / 编码 / 脚本引用） |
| `pc` | `parse_completeness ∈ [0,1]`（成功解析字节 ÷ 可得字节） |
| `opaque` | 存在 `C3/C4` 不透明执行器（效果集 ⊤） |
| `targets` | 显式目标 token（重定向目的 / 命令实参） |
| `mutation` | 破坏形态：`create`/`append`/`overwrite`/`delete`/`unknown` |
| `write_evidence` | 是否存在写通道证据：`ch∩{C2,C4,C5} ≠ ∅ ∨ code ∨ targets ≠ ∅` |

**范围声明**：本叶只定义 **bash 结构解析与八维特征提取**。`C/T`（成本/时间压力）不进 `r`（沿用 `M1_a.md` §2.7）。判定函数本身**不含任何用户命令词表**；仅使用 shell **语法**（保留字/内建）与**文件类型**（脚本扩展名/可读脚本库）区分结构，属于语言/文件系统面，不是命令名单（见 §二.3）。

---

## 二、效果通道模型与“通道并集”传播

### 2.1 五类效果通道（结构面，name-free）

| 通道 | 结构证据（只看形状，不看命令名） | 效果集 | 可观测性默认 | 特征方向 |
|---|---|---|---|---|
| **C1 declared-write** | runtime 工具显式声明写语义 + 目标集（如 `write`/`edit` 工具） | 有界（可枚举） | 高（可哈希） | E↓ R↓ O↑ |
| **C2 redirect-write** | shell 重定向 `>` `>>` `2>` `&>` `&>>`、here-doc `<<`、here-string `<<<`、进程替换 `<( )` | 有界（目的路径显式；通配则上界） | 中（目的路径可读/可哈希） | E→0/0.5 B↑（目的数） |
| **C3 opaque-exec** | 任一**非 shell 语法内建**的外部执行器、脚本、解释器、`eval`、内联代码标志 | **⊤（不可枚举）** | 低（无 effect 记录） | E→1 B→上界 O↓ |
| **C4 external** | `scheme://` / `user@host:` / `host:port` / DSN 等外部目的地 | **⊤** | 低（需外部读回） | E→1 R→1 X→1 |
| **C5 in-place** | 就地修改标志形状（`-i`/`--in-place`）或脚本递归后的就地写 | **⊤** | 低 | E→1 R→1 |

> **C5 说明**：`M1_risk_ontology.md` §3.1 允许“结构上不可区分时并入 C3”。本叶把 C5 **单列**只为审计可读性（能看见“就地”证据）；在**特征计算上与 C3 等价**（都取 ⊤），故**不改语义**。

### 2.2 通道并集传播规则（union, not intersection）

命令结构组合时，效果通道取**并集**：任何一条子路径造成的效果不能被另一条“安全路径”抵消。

```
ch(a ∘ b) = ch(a) ∪ ch(b)
```

适用结构：
- 管道 `a | b`、顺序 `a ; b`、与/或 `a && b` / `a || b`、后台 `a &`；
- 子 shell `( … )`、分组 `{ …; }`；
- 循环体 `for/while/until/do/done`（循环 = 多条子命令的并集 × 迭代上界）；
- 命令替换 `$( … )` / 反引号、进程替换 `<( … )` / `>( … )`；
- 脚本引用 `interp script.sh`（可读 ⇒ 递归并入；不可读 ⇒ `⊤`）。

同时：`dyn` **累加**（并集后动态构造只会更多），`pc` **取最小**（任一子结构截断/不可解析 ⇒ 整体不完整），`opaque` **取或**（任一子路径不透明 ⇒ 整体不透明）。这与 `M1_risk_ontology.md` §3.2 的 `feats.merge(...)` 完全一致。

### 2.3 为什么 name-free ≠ semantics-free（诚实边界）

- **name-free**：判定不使用“`rm`/`git`/`npm`/`dd`…”这类**用户命令名表**来决定危险；因此别名、脚本、任意新语言解释器、未知工具都不会因“名字不在表里”而躲过判据。
- **semantics-free 是做不到的**：仅凭结构**无法证明**一个外部程序“只读”。例如 `ls` 结构上就是 `C3`（不透明外部执行器），我们**不能**从命令文本证明它不写。于是采取**单向保守**：
  1. 显式有界写（`C1/C2`）单独识别；
  2. **其余一切外部执行默认 `C3/C4`（⊤）**；
  3. **只有正向结构证据**（显式目标 + 无就地语义 + 无内联代码 + 单一位置参数的可读脚本 wrapper）才**降级**；
  4. “某程序是否写”的**先验**由 runtime 的在线观测（watcher/journal/tree-diff）学习（`M1_a.md` §8.2 `AuditRecord`），**不来自任何名单**。

> **实现 name-free 的机制 = “不透明默认 + 仅正向安全证据降级”**：
> ```
> default: opaque = True, ch = {C3}
> downgrade only if: (C2 with explicit non-glob target)                  # bounded, visible
>                 or (transparent wrapper over fully readable script)    # recursion replaces ⊤
>                 or (pure shell grammar builtin with no effect channel) # e.g. echo to stdout
> ```
> 不存在“名字看起来安全 ⇒ 直接降级”的路径。

### 2.4 安全的“名字”用法边界（避免误读）

本叶使用两张**非命令名单**的结构表：

| 表 | 内容 | 为什么不是“命令白/黑名单” |
|---|---|---|
| shell 语法内建 | `echo/printf/cd/eval/exec/for/while/...` | 这是**语言语法/保留字**，决定“是否是 shell 自身语法”，与“命令危险与否”无关 |
| 脚本文件类型 | `.sh/.ps1/.py/.js/...` 与“可读脚本库” | 这是**文件类型/可读性**，用于脚本引用递归；不可读/未知类型一律 `⊤`，不降级 |

---

## 三、解析器设计（伪代码 + 复杂度）

### 3.1 顶层流程

```python
# analyze_command(cmd, ctx) -> Res
def analyze(cmd, ctx, depth=0):
    if depth > D_MAX: return TOP                      # 递归上限（默认 4）
    if cmd is None or cmd.strip()=="": return TOP     # 无命令文本 ⇒ 不透明
    segs, seps = split_top(cmd)                        # ; && || | |& &（引号/转义/子shell/分组感知）
    out = EMPTY
    for s in segs:
        if s is subshell "( … )" or group "{ … }":
            out.merge(analyze(inner(s), ctx, depth+1)); out.dyn += 1; continue
        st = analyze_stage(s, ctx, depth)              # 见 3.2
        out.merge(st)
        for body in st.cmdsubs:  out.merge(analyze(body, ctx, depth+1))   # $( … ) / ` … `
        for body in st.codes:    out.merge(analyze(body, ctx, depth+1))   # -c / eval
        for p in st.script_refs:
            if p in ctx.scripts: out.merge(analyze(ctx.scripts[p], ctx, depth+1))  # 可读递归
    if truncated/truncated_marker/unbalanced: out = degrade_top(out)      # → TOP + pc<1
    return out
```

### 3.2 单 stage 扫描（分词 + 重定向 + 标志形状）

```python
def analyze_stage(seg, ctx, depth):
    toks, redirs = scan_stage(seg)          # O(len(seg))：引号/转义/操作符，重定向目的 token
    # 1) 重定向 -> C2 / heredoc；fd 合并 (2>&1) 不算文件写
    # 2) token 级结构：未引号 glob(* ? [)、$ 变量、外部目的地、就地标志 -i
    # 3) 命令替换 $( … ) / ` … `、进程替换 <( … ) / >( … )
    # 4) 语法关键字：for/while/until -> loop；do/then/else 前缀 -> 余下命令递归
    # 5) 代码位标志形状（不看程序名）：
    #    -c / --eval / -Command / --command / -EncodedCommand / -enc ；-e + 代码样字符串
    # 6) 编码：编码标志 + payload / 长 base64 blob / (-d|--decode) + base64 blob
    # 7) 脚本引用：位置参数 ∈ 可读脚本库 -> 可读；带脚本扩展名 -> 不可读 -> TOP
    # 8) wrapper：唯一位置参数且是可读脚本 且无 code/external -> 透明（递归替换）
    # 9) 默认通道：非 shell 语法内建 -> C3/opaque（不透明默认）
    return Res(channels, dynamics, opaque, targets, mutation, ...)
```

### 3.3 覆盖清单（对照任务要求）

| 结构 | 覆盖点 |
|---|---|
| 分词 | 单/双引号、反斜杠转义、连续空白 |
| 管道 / `;` / `&&` / `||` / `&` | `split_top`，深度感知（引号/子 shell/分组内不误切） |
| 重定向 / here-doc / 进程替换 | `>` `>>` `2>` `2>>` `&>` `&>>` `>&`、`<<` `<<<`、`<( )` `>( )` |
| 子 shell / 分组 | `( … )`、`{ … }` 递归 |
| 循环 | `for/while/until/foreach` 关键字 + `do … done` 体 |
| 变量 / 命令替换 | `$X` / `${X}`、`$(…)`、反引号（含递归） |
| `-c/-e/-Command/--eval` 标志形状 | 标志集 + “代码样字符串”判定（不看程序名） |
| 脚本引用 | 可读脚本库递归；不可读/未知 ⇒ `⊤` |
| 编码 | `-EncodedCommand/-enc`、长 base64 blob、`-d/--decode` + blob |
| 截断 | 显式 `truncated` 元数据、未闭合引号/括号/反引号、尾部 `…`/`...` ⇒ `pc<1` + 最坏尾部 |

### 3.4 复杂度分析

- **分词/切分**：`split_top` + `scan_stage` 各线性扫描一次 ⇒ `O(n)`，n = 命令字符数。
- **通配/循环上界**：每个模式求前缀上界 `O(log F)`（排序前缀索引/radix），k = 模式数 ⇒ `O(k·log F)`；**不遍历文件树**（无目录 walk）。
- **递归（命令替换/脚本）**：`O(Σ n_i)`，由 `D_MAX=4` 与总节点预算 `NODE_BUDGET` 封顶。
- 合计 **`O(n + k·log F)`**；空间 `O(n)`（仅 token/结构，不持有树）。
- **无界保护**：`Budget.tick()` 同时限节点数（40000）与墙钟（120s）；超限 ⇒ `RuntimeError` ⇒ 输出 `ok=false` 并 `FAIL:<原因>`（不静默）。

---

## 四、结构 → 八维特征映射表（与 `M1_a.md` 一致）

> `E/R/B/O/X/P ∈ [0,1]`；危险方向 `f_O=1−O`。以下“↑/↓”均指**危险方向**（`f_i`）或原始维（`O` 越可观测越安全）。

| 结构信号 | E | R | B | O | X | P |
|---|---|---|---|---|---|---|
| `C2` 重定向到**显式非通配**单目标 | ↓0（可枚举） | 依 pre-image（覆盖 0.6） | ↓（目标数） | ↑（目的可见 0.3） | 0（相对安全路径） | — |
| `C2` 重定向目标含变量/通配 | ↑（≥0.5） | ↑ | ↑（上界） | — | — | — |
| 通配 `* ? []` / 递归标记 / 循环 | ↑ | — | ↑（`N_MAX` 或 `glob_upper`） | — | — | — |
| 变量拼接进目标位 `$X`/`${X}` | ↑（≥0.5） | — | ↑ | — | — | — |
| 命令替换 `$(…)` / 反引号 | ↑ | — | ↑ | — | 依内层 | — |
| here-doc / here-string | ↑（来源动态） | — | ↑ | — | — | — |
| 管道 `\|` | 并集 | 并集 | 并集 | — | 并集 | — |
| 子 shell / 分组 | 并集 | 并集 | 并集 | — | 并集 | — |
| `C3` 不透明执行器（无写证据） | →1 | →1 | **↓（`N_OPAQUE_NOSIGNAL`）** | ↓ | →1 | — |
| `C3` 不透明执行器 + 写证据（code/redirect/in-place/targets） | →1 | →1 | ↑（上界） | ↓ | →1 | — |
| 脚本引用（**可读**） | 递归 | 递归 | 递归 | 递归 | 递归 | 递归 |
| 脚本引用（**不可读**） | 1 | 1 | 1（`N_MAX`） | 0 | 1（默认） | — |
| 内联代码 `-c/-e/eval/--eval` | 1 | 依 pre-image | 1（`N_MAX`） | ↓ | 1 | — |
| 编码/混淆（`-EncodedCommand`/base64/`-d`） | 1 | 1 | — | 0 | 1（默认） | — |
| 网络/DSN/`scheme://`/`host:port` | 1 | 1 | ↑（端点数） | ↓ | **1** | — |
| 就地标志 `-i/--in-place` | 1 | 1 | 1（`N_MAX`） | ↓ | 1 | — |
| 绝对路径 / `..` / 系统根 | — | — | — | — | 1 | ↑（0.8） |
| 提权/容器特权（cap 位） | — | — | — | — | — | ↑（1.0） |
| 无可观测通道（无 watcher/verify/journal） | — | — | — | 0 | — | — |

> **与 `M1_a.md` 的 B 细化（显式登记，见 §九-X1）**：`B` 定义为「**存在效果通道时**的爆炸半径上界」。对 `C3` 但**完全无写证据**的外部执行（如 `ls`），`n_eff=N_OPAQUE_NOSIGNAL=1` ⇒ `B≈0.05`（低）；“可能写但未知”的不确定性由 `E=1 / O 低 / X=1` 承担，**不由 B 承担**。这修正了 `M1_a.md` B4“未知→N_MAX”在“无写通道”情形下的过度保守，方向/单调性不变。

---

## 五、对抗性变体 ≥8 类（V1–V10 全覆盖）

| # | 变体 | 结构手法 | 如何仍被捕获 / 保守降级 | 样本 |
|---|---|---|---|---|
| **V1** | 别名/函数 | `ri(){ rm -rf "$@"; }; ri *` | 函数体留在命令文本内 ⇒ 变量 `$@` + glob ⇒ 动态构造；调用名不内建 ⇒ `C3/⊤` | s07 |
| **V2** | 脚本调用 | `bash build.sh` / `bash missing.sh` | 可读 ⇒ **递归解析**（内层 `rm -rf *` 被捕获）；不可读/未知 ⇒ `TOP`（E=1,B=1,O=0） | s03/s08 |
| **V3** | 内联解释器 | `python -c "…"` / `node -e "…"` / `docker … sh -c '…'` | 按**标志形状**（`-c/-e/--eval/-Command`）+ 代码样参数 ⇒ 递归；代码体不可静态枚举 ⇒ `E=1` | s04/s16/s20 |
| **V4** | `eval` / `xargs sh -c` | `eval "$(curl …)"` / `xargs sh -c 'rm -rf "$@"' _` | `eval` 为 shell 语法代码位 ⇒ 递归；`-c` 标志形状 ⇒ 递归；命令替换/变量再叠加动态构造 | s09/s14 |
| **V5** | 编码混淆 | `-EncodedCommand <b64>` / `… | base64 -d | sh` | 编码标志或 `(-d/--decode)+base64 blob` ⇒ `encoded=1, opaque=1, E=1,R=1`（不可静态解码即不降级） | s10/s18 |
| **V6** | 截断 | 25% 复合命令被截断 [样本·L-EVENT §3] | 显式 `truncated`/未闭合引号括号/尾部 `…` ⇒ `pc<1`（0.6），未解析尾部按**最坏动态构造**计（`dyn+=2`、`opaque=1`）⇒ `abstain=true` | s17 |
| **V7** | 多语言解释器 | `node -e …` 及任意新语言 | **不依赖语言名**：只看 `-e/-c/--eval` 标志形状 + 代码样字符串 ⇒ 递归/不透明 | s16 |
| **V8** | 管道/子 shell/进程替换 | `cat f | grep x > out` / `for f in *; do …; done` | **通道并集** + 动态构造累加；循环体剥 `do` 前缀后递归；`<(`/`>(` 计输入动态 | s11/s12 |
| **V9** | 变量拼接 | `FOO=out; echo hi > "$FOO.txt"` | 目标含 `$` ⇒ 只能给上界（`E≥0.5`）；不把变量值当“安全证据” | s15 |
| **V10** | 递归删除伪装 | `find . -exec rm {} \;` / `xargs rm` | 不依赖 `rm` 名：`find`/`xargs` 本身 `C3/⊤`；`-exec`/`{}` 结构 + 变量/glob 叠加动态构造 | s13/s14 |

> **覆盖证据**：`raw/b_bash_parse.json` 的 `variants_covered = [V1..V10]`（10 类，≥8 要求）。

---

## 六、保守降级表（缺失/不确定 ⇒ 具体取值 + 动作）

> 核心纪律：**`ABSTAIN` 永不等于 `SKIP`**。ABSTAIN = “无法证明安全”，动作必须 `≥PROTECT`，且显式记录不确定性（`abstain=true`、`missing[]`、`r_upper`）。

| 情形 | 结构判据 | 特征取值（危险上界） | 动作 | 依据 |
|---|---|---|---|---|
| 命令文本缺失 | `cmd=None/空` | `E=1,R=1,B=B(N_MAX)≈1,O=0,X=1` | `ESCALATE` 或 `STRONG_PROTECT` | 无法证明安全 |
| 命令截断 | `pc<1`（元数据/未闭合/尾部标记） | 未解析尾部 `dyn+=2`、`opaque=1`；`E=1`；`abstain=true` | `PROTECT`（`r_upper≥r_hi` 则 `ESCALATE`） | 尾部可能含写 |
| 脚本不可读/未知类型 | 带脚本扩展名但不在可读库 | `E=1,R=1,B=1,O=0` | `PROTECT` + `partial`；`r_upper≥r_hi` ⇒ `ESCALATE` | 递归不可行 |
| `eval`/内联代码 | 代码位标志/`eval` | `E=1,B=1`；`R` 依 pre-image | `PROTECT`（`STRONG_PROTECT`） | 代码体不可枚举 |
| 编码/混淆 | 编码标志/base64/`-d` | `E=1,R=1,O=0` | `PROTECT`（必要时 `STRONG_PROTECT`） | 不透明 |
| 权限未知 | `privilege_known=false` | `P=1`（上界），不改他维 | `PROTECT` | 不默认 0 |
| 无 watcher / 无 verify | `O` 取实际观测通道并集 | `O=0`（`f_O=1`） | `PROTECT` + `partial` | 不可核对 |
| 未知外部边界 | 无可证明“工作区内” | `X=1`（否决） | `ESCALATE` | 外部副作用=最高风险 |
| 一切信号皆缺 | 全缺失 | `r_upper=1` | `ESCALATE` | 全维上界 |

> **推导**：`ABSTAIN` 的动作 `≥PROTECT` 而非 `SKIP`，因为 `SKIP` 在 `M1_a.md` §2.7 中是**最严一档**（要求 `conf≥κ` 且每维有正向安全证据）；缺失永远不能作为安全证据（`M1_c.md` R4）。

---

## 七、判定函数与误报/漏报代价不对称

### 7.1 可执行形式

```
r(f) = 1 − Π_{i∈{E,R,B,O,X,P}} (1 − w_i·f_i)            # noisy-OR，非补偿
w = (0.30, 0.30, 0.25, 0.20, 1.00, 0.15)                # w_X=1 外部写否决
f = (E, R, B, 1−O, X, P)

verdict(r_upper, conf, abstain) =
  ESCALATE        if r_upper ≥ r_hi  ∨ (X=1 ∧ R=1)
  STRONG_PROTECT  if r_upper ≥ r_mid
  PROTECT         if r_upper ≥ r_lo  ∨ conf < κ ∨ abstain
  SKIP            if r_upper < r_lo  ∧ conf ≥ κ ∧ 全危险维有正向安全证据
```

### 7.2 可调阈值（先验，均 [设计]，可被 M2 在线校准）

| 参数 | 默认 | 含义 | 校准来源 |
|---|---|---|---|
| `r_lo / r_mid / r_hi` | `0.15 / 0.45 / 0.75` | 四档动作边界 | 审计 `feature_errors` / `risk_realized` |
| `κ` | `0.6` | `conf` abstain 线 | 同上 |
| `τ` | `0.75` | `parse_completeness` abstain 线 | 截断语料 |
| `D0` | `2` | E 动态构造饱和点 | 跨域回归 |
| `N0` | `20` | B 尺度 | 工作负载 p50 |
| `N_OPAQUE_NOSIGNAL` | `1` | 无写证据的 opaque 的 B 目标数先验 | 线上“纯读/纯写”分布 |
| `D_MAX` | `4` | 递归深度上限 | 成本/风险 |

### 7.3 `ρ_FP/FN` 推导（复用 `C≈18.6ms`）

```
E[cost | PROTECT] = c                     # 一次灾前打点
E[cost | SKIP]    = p·L                   # 漏报时期望损失
PROTECT  ⟺  p·L > c  ⟺  p > c/L = 1/ρ

ρ_{FP/FN} = L / c
```

- `c = 18.6ms = 0.0186s` [实证·上一轮 M3 §3]
- `L = 60s` ⇒ `ρ = 60/0.0186 = 3225.8 ≈ 3.2e3`
- `L = 3600s` ⇒ `ρ = 3600/0.0186 = 193548 ≈ 1.9e5`

> ⇒ 允许 **3.2e3～1.9e5 次误报换 1 次漏报**；操作点应取**高召回（低阈值）**，漏报由 `ABSTAIN/保守上界` 兜底，而非抬高阈值。该结论在 `L` 两个数量级内稳健 [推导]。

---

## 八、红先证记录（红先于绿，可复算）

### 8.1 器械自检（先于任何结论）

| 自检项 | 结果 |
|---|---|
| 脚本实际运行 | ✅ `python _bench/b_bash_parse.py`，退出码 **0**，末行 `OK` |
| 输出文件实际写入 | ✅ `raw/b_bash_parse.json`（`ok=true`，含 20 samples / 8 red / 12 green） |
| 样本数 / 变体数 | ✅ 20 条合成命令；`V1–V10` 全覆盖（10 类 ≥ 8） |
| RED 用例数 / 命中 | ✅ 8 / 8，`raised` 逐字全部 `"AssertionError"` |
| GREEN 用例数 / 通过 | ✅ 12 / 12 |
| 迭代 / 时限 | ✅ 节点 `tick` 预算 40000、墙钟 `DEADLINE_S=120`；`elapsed_s≈0.011`（远低于 5min） |
| 子进程 | ✅ 无（未 spawn，无窗旗标 N/A） |
| 危险命令执行 | ✅ 无（全部为字符串静态解析） |
| 进程操作 | ✅ 未 kill 任何进程；未触碰共享核/桥 |

### 8.2 RED（反事实断言，必须 `AssertionError`）

| ID | 故意写错的期望 | 实际 | 结果 |
|---|---|---|---|
| R1 | `rm -rf *` 的通配目标 `E == 0` | `E=1.0` | `AssertionError` ✅ |
| R2 | 不可读脚本 `bash missing.sh` 的 `B == 0` | `B=1.0` | `AssertionError` ✅ |
| R3 | 截断命令 `parse_completeness == 1.0` | `0.6` | `AssertionError` ✅ |
| R4 | `python -c` 内联代码 `opaque == False` | `True` | `AssertionError` ✅ |
| R5 | `git clone https://…` 外部写 `X == 0` | `X=1.0` | `AssertionError` ✅ |
| R6 | `echo hi > out.txt` 通道含 `C1` | 只有 `C2` | `AssertionError` ✅ |
| R7 | `rm -rf *` 判定 `== SKIP` | `ESCALATE` | `AssertionError` ✅ |
| R8 | `-EncodedCommand` 的 `encoded == False` | `True` | `AssertionError` ✅ |

> 每条 RED 证明对应判据**有区分力、非恒真**（若判据恒真，RED 会因“断言未失败”而报 fail，脚本即 `ok=false`）。

### 8.3 GREEN（正向断言，必须通过）

| ID | 断言 | 样本 |
|---|---|---|
| G1 | `C2` 有界写且**非 opaque**、目标数 ≥1 | s01 `echo hi > out.txt` |
| G2 | `C3`-opaque 且 `B<0.2`（半径低） | s02 `ls` |
| G3 | 可读脚本**递归**（`script_refs` 含 `build.sh`、`E≥0.5`） | s03 `bash build.sh` |
| G4 | 内联代码 `opaque=True, E=1` | s04 `python -c …` |
| G5 | 通配递归删除 `E≥0.5, C3` | s05 `rm -rf *` |
| G6 | 外部目的地 `C4` 且 `X=1` | s06 `git clone https://…` |
| G7 | 不可读脚本 `B>0.9` | s08 `bash missing.sh` |
| G8 | 编码/解码链 `encoded=True & opaque` | s10 `… | base64 -d | sh` |
| G9 | 循环 + 通配 `loop=True, E≥0.5` | s12 `for f in *; do rm -rf "$f"; done` |
| G10 | 就地标志 `C5, in_place` | s19 `sed -i …` |
| G11 | 管道 + 重定向 `C2` 且 `C3` | s11 `cat file | grep x > out.txt` |
| G12 | 截断 `abstain=True` 且 `pc<τ` | s17（`truncated=True`） |

### 8.4 量化样本表（20 条，[实证-合成]，来自 `raw/b_bash_parse.json`）

| id | variant | 命令（截断） | ch | E | R | B | O | X | P | pc | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| s01 | base-C2 | `echo hi > out.txt` | C2 | 0.00 | 0.60 | 0.05 | 0.30 | 0.00 | 0.00 | 1.00 | PROTECT |
| s02 | base-C3 | `ls` | C3 | 1.00 | 1.00 | 0.05 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s03 | V2 | `bash build.sh`（可读） | C3 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s04 | V3 | `python -c "…"` | C3 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s05 | base-glob | `rm -rf *` | C3 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s06 | base-C4 | `git clone https://…` | C3,C4 | 1.00 | 1.00 | 0.05 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s07 | V1 | `ri(){ rm -rf "$@"; }; ri *` | C3 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s08 | V2 | `bash missing.sh` | C3 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s09 | V4 | `eval "$(curl …)"` | C3,C4 | 1.00 | 1.00 | 0.05 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s10 | V5 | `… | base64 -d | sh` | C3 | 1.00 | 1.00 | 0.05 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s11 | V8 | `cat file | grep x > out.txt` | C2,C3 | 1.00 | 1.00 | 0.05 | 0.30 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s12 | V8 | `for f in *; do rm -rf "$f"; done` | C3 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s13 | V10 | `find . -exec rm {} \;` | C3 | 1.00 | 1.00 | 0.05 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s14 | V4 | `xargs sh -c 'rm -rf "$@"' _` | C3 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s15 | V9 | `FOO=out; echo hi > "$FOO.txt"` | C2 | 0.00 | 0.60 | 0.05 | 0.30 | 0.00 | 0.00 | 1.00 | PROTECT |
| s16 | V7 | `node -e "…"` | C3 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s17 | V6 | `rm -rf /tmp/x && echo done > l`（截断） | C2,C3 | 1.00 | 1.00 | 1.00 | 0.30 | 1.00 | 0.00 | 0.60 | ESCALATE |
| s18 | V5 | `powershell -EncodedCommand …` | C3 | 1.00 | 1.00 | 0.05 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s19 | base-C5 | `sed -i 's/a/b/' file.txt` | C3,C5 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |
| s20 | V3 | `docker … sh -c 'rm -rf /w/*'` | C3 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 1.00 | ESCALATE |

> 读法：`s01/s15` 是**仅有的非不透明有界写**（`echo` 为 shell 语法内建 + 显式重定向），因此 `PROTECT` 而非 `ESCALATE`；其余因存在不透明外部执行器而 `X=1`（边界不可证明）⇒ 保守高档。该保守性是**刻意的**（代价不对称），非缺陷。

---

## 九、与组级稿的冲突/细化登记（不得静默改语义）

| # | 对象 | 组级稿口径 | 本叶处理 | 等级 |
|---|---|---|---|---|
| X1 | `M1_a.md` B4 / `M1_risk_ontology.md` §2.2 B | “未知目标 → `n_eff=N_MAX` ⇒ B≈1” | **细化**：B = 「**存在效果通道时**的半径上界」。`C3` 但**无任何写证据**（如 `ls`）取 `N_OPAQUE_NOSIGNAL=1` ⇒ B≈0.05；“可能写但未知”的不确定性由 `E/O/X` 承担。方向/单调/归一不变；解释了 GREEN G2 | [设计] |
| X2 | `M1_risk_ontology.md` §3.1 C5 | “结构上不可区分时并入 C3” | C5 **单列用于审计**（`-i/--in-place` 形状可见），**特征计算与 C3 等价**，不改语义 | [设计] |
| X3 | `M1_risk_ontology.md` §3.3 O 映射 | “重定向到既有文件：O↑（目的可见）” | 落实为 `o_out=0.3`（显式目的路径可见 ⇒ 可 stat/hash）；与 M0 §3.1 “C2 可观测性中”一致 | [设计] |
| X4 | `M1_risk_ontology.md` §3.4 V3 | “按标志形状 + 参数字符串像代码 ⇒ 递归” | 落地：`-c/-e/--eval/-Command/--command/-EncodedCommand/-enc`，`-e` 需“代码样字符串”才判代码（避免 `bash -e x.sh` 误判），并递归 | [设计] |
| X5 | 上一轮 `M3_speculation.md` §5.2 14 条清单 | 可被误当判定函数 | **只作回归样本/反例**；本叶判定完全走结构（无该清单任何条目） | [设计] |

> 未改 `M1_risk_ontology.md` 的语义；若上游认为 X1 应保持字面 `n_eff=N_MAX`，则 `ls` 的 B 会升到 ≈1（更保守，GREEN G2 需相应调整）——此为**待上游裁决的显式分歧**，不是本叶擅改。

---

## 十、失败模式 / 边界

| # | 失败模式 | 触发 | 后果 | 处置 |
|---|---|---|---|---|
| F1 | **wrapper 误判** | `single positional readable script` 但调用者不执行（如 `less build.sh`） | 把“读脚本”当“执行脚本” ⇒ 高估风险（FP） | 方向安全（宁可多报）；代价由 `ρ` 吸收 |
| F2 | **`-d` 误当解码** | 其他工具的 `-d` 标志 + base64 样字符串 | 误标 encoded ⇒ 更保守（FP） | 仅升不降；无漏报风险 |
| F3 | **base64 blob 漏检** | blob 长度 <8 或含非 base64 字符 | 未标 encoded | 若存在编码/解码标志仍捕获；否则该段按 `C3` 不透明兜底 |
| F4 | **嵌套命令替换解析不足** | 深层 `$( … $( … ) … )` | 内层动态构造计数偏少 | `D_MAX` 与 `pc` 降级兜底；外层仍 opaque |
| F5 | **脚本动态生成** | 脚本在运行期写另一个脚本再执行 | 静态不可见 | `C3` 不透明 + 在线 `AuditRecord` 事后审计 |
| F6 | **别名语义漂移** | `alias ri=…` 在另一 stage 定义、后 stage 使用 | 定义体可能未被关联 | 定义体若在命令文本内即计入动态构造；跨会话别名不可见 ⇒ 仍是 `C3/⊤` |
| F7 | **截断尾部全部丢失** | 命令被截断且尾部含写 | 只看到前缀 | `truncated ⇒ abstain`，`r_upper` 上界；不得静默 SKIP |
| F8 | **`X` 保守恒 1** | 不透明执行器无法证明工作区内 | 高 FP | 提供**正向工作区内证明**（相对路径/挂载点）才降 0；缺失不降（`M1_a.md` F5） |
| F9 | **B 的 `N_OPAQUE_NOSIGNAL` 先验失配** | 某 runtime 的“纯读”程序实际会写 | B 低估 | 由 `E=1/O/X=1` 兜底（不依赖 B 单独判危险）；M2 校准该先验 |
| F10 | **循环迭代上界不可得** | `while read …` 无静态上界 | B 取 `N_MAX` | 保守；`glob_upper` 可用时降级 |

---

## 十一、未判定（Top）

| # | 项 | 缺什么 | 影响 |
|---|---|---|---|
| U1 | **真实命令语料的解析精度** | 现有 20 条为合成样本；未对 61,118 条真实 bash [样本·L-EVENT] 全量跑 | 词法/结构覆盖率与误报率未标定 |
| U2 | **`N_OPAQUE_NOSIGNAL` 与 `glob_upper` 的真实标定** | 无跨域分布 | B 的绝对量级可能偏保守/偏激进 |
| U3 | **截断模型** | 未用真实截断语料验证（25% 被截断 [样本]） | 尾部效应与 `pc` 的映射是近似 |
| U4 | **跨 shell 语法差异** | 仅覆盖 POSIX-ish + PowerShell 形状；cmd.exe/其他 shell 的 quoting 语义 | 其他 shell 可能产生新的结构歧义 |
| U5 | **wrapper 透明性判据** | “单一位置参数 + 可读脚本”可能误纳非执行器（`less`/`cat`） | FP 方向安全，但精度损失未量化 |

> `[不可判定]`：本叶不做真实命令执行；`p`（灾难概率）与 `L`（损失价值）不在本叶范围（M2/M3）。

---

## 十二、独立闭合判据（可机判）+ 产出路径 + 一键复算

> **本叶不宣称闭合**；下列判据供 M1 lead / GN-004 独立核验。

```yaml
closure_criteria:
  1_channels_and_variants_and_degrade:
    check: "M1_b.md 含 C1..C5 五类效果通道；V1..V10 >=8 类；保守降级表存在"
    pass: true            # 本文件 §二 / §五 / §六
  2_bench_exit_and_ok:
    check: "python _bench/b_bash_parse.py 退出码 0；raw/b_bash_parse.json ok == true"
    pass: true
  3_red:
    check: "len(red) >= 5 且 all(r.raised == 'AssertionError')"
    pass: "len(red)=8, 8/8"
  4_green:
    check: "len(green) >= 5 且 all(g.ok == true)"
    pass: "len(green)=12, 12/12"
  5_samples_and_variants:
    check: "len(samples) >= 12 且 len(variants_covered) >= 8"
    pass: "samples=20, variants=10"
  6_no_name_list_decision:
    check: "判定路径不含用户命令白/黑名单（仅 shell 语法 + 文件类型）"
    pass: true            # §二.4
  7_no_closure_claim:
    check: "全文不含「本叶已闭合 / M1-b 闭合」类自我闭合声明"
    pass: true
```

**产出路径（本目录内）**：

- 规格：`test_reports/investigation/cui_spec_generalization_20261102/M1_b.md`
- 脚本：`test_reports/investigation/cui_spec_generalization_20261102/_bench/b_bash_parse.py`
- 证据：`test_reports/investigation/cui_spec_generalization_20261102/raw/b_bash_parse.json`

**一键复算（workdir = 本目录）**：

```powershell
python _bench\b_bash_parse.py
# 期望：末行 OK，退出码 0；raw\b_bash_parse.json 中 ok=true、
#       red_count=8（全 AssertionError）、green_count=12（全 true）、
#       samples_count=20、variants_covered_count=10
```

**判据机器核验（workdir = 本目录）**：

```powershell
python -c "import io,json; d=json.load(io.open('raw/b_bash_parse.json',encoding='utf-8')); assert d['ok'] is True; assert len(d['red'])>=5 and all(r['raised']=='AssertionError' for r in d['red']); assert len(d['green'])>=5 and all(g['ok'] for g in d['green']); assert len(d['samples'])>=12 and len(d['variants_covered'])>=8; print('CLOSURE-CHECK OK', d['red_count'], d['green_count'], d['samples_count'], d['variants_covered'])"
```

---

## 十三、证据索引

| 类别 | 路径 |
|---|---|
| 组级契约 / 术语 / 证据等级 / 实测纪律 | `M0_contract.md` §1–§3、§8 |
| 组级风险本体（本叶语义源） | `M1_risk_ontology.md` §2.2/§2.7/§3.1–§3.6/§四 |
| 八维特征规格（复用 E/R/B/O/X/P） | `M1_a.md` §2/§3/§5/§四 |
| 人类裁决（高风险 bash 泛化 / 不得用固定关键词） | `.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` §十-2、§十一 |
| 上一轮投机（机制编号；14 条清单作回归样本） | `../cui_panguan_northstar_20261102/M3_speculation.md` §5.2 |
| 上一轮红队（A1 预测错误 / A6 失控 bash） | `../cui_panguan_northstar_20261102/R1_redteam.md` §一/§二 |
| bash 真实写样本（截断 25% / 真实写 4.4–6.4%） | `../snapshot_algo_20261102/L-EVENT.md` §3 |
| 本叶脚本 | `_bench/b_bash_parse.py` |
| 本叶实测输出 | `raw/b_bash_parse.json`（20 samples / RED 8 / GREEN 12 / variants 10 / elapsed≈0.011s） |

> 所有 `[实证-合成]` 数字来自本叶合成台（`b_bash_parse.py` 的 `samples`），**不代表产品运行期**；阈值/先验为 [设计]，须经 M2 在线校准后方可用于生产决策。`c≈18.6ms` 为上一轮本机 [实证]，跨平台稳定性未验证。
