# WP4 验证与度量方案 — 「命令命中率」改造的可证伪验收

> 角色：叶（验证设计，不实现）。只读现状；唯一写入 = 本方案稿。
> 纪律：通道A（§4.10）+ 通道B（§4.13 / rules-MDLT，唯一入口 `test_reports/_harness/test_entry_adapter.py`）；
> 判定值 `PASS/FAIL/BLOCKED/UNDECIDABLE`；单案≤120s / 整轮≤300s；红先证；资源门 avail≥6144MB、RSS≤1GB。
> 本稿所有数字门槛若未取到目标环境 → 写「本机不可判定」，不得 PASS。

## 〇、结论先行

1. **主指标是任务级、经外部 oracle 验证的首次通过率（TFPR），不是 tool 的 `exit_code==0`，也不是模型自述。**
   依据现状：`_run_bash`（builtin_tools.py:1828-1832）用 `proc.returncode` 生成 `content.exit_code`，而 F6/F7/F8 三种静默失败会产出 `exit_code=0 / ok=true`；把 `exit_code` 当成功判据 = 把失败藏起来。
2. **「不再猫鼠游戏」= 重试链消失 + 静默失败归零 + 绕法命令占比下降**，三者各有可复算分母；任一单独下降都不足以宣称有效。
3. **先测后改**：Phase0 先建基线（仅加采集，不改行为），每个改动点必须先在现状代码上跑出 RED，才能进入 GREEN 实现；否则判据恒真是假绿。
4. 跨平台无法取证的环境 → 「本机不可判定」+ 给出目标机可执行命令清单；禁止以静态推断冒充实测。

---

## 一、指标定义表

「步（step）」= 一个带可校验后置条件的意图动作（读文件X / 列目录Y / 写内容C）；一个任务由若干步组成。**成功只由 oracle 判定**（文件字节 / DB 行 / 进程退出码），不读模型文本、不看 `ok`。

| 角色 | 指标 | 精确定义 | 分母 | 数据源 |
|---|---|---|---|---|
| **主** | **TFPR**（任务首次通过率） | 任务在**首次通过**内正确完成的比例：首次通过 = 从任务开始到 oracle 判定完成之间，**没有任何一次**命中失败分类学的工具结果（见§二）；一旦出现失败类即该任务首次通过失败，无论最终是否靠重试补齐 | 冻结语料中被**实际尝试**的任务数；**排除** BLOCKED/UNDECIDABLE、以及 DUT 自身长任务（§4.16「被测行为本身」） | `tool.result` 序列 + 任务 oracle |
| 辅1 | **MCC**（完成平均命令数） | 到达 oracle 通过所需的 bash `tool.call` 总数 / 已完成任务数；含重试 | 已完成任务数 | `tool.call` 计数 |
| 辅2 | **SFI**（静默失败发生率） | 命中「静默类」（F2/F4/F6/F7/F8）的工具结果数 / 工具结果总数；替代口径：下游 oracle 与工具自报不一致的次数 / 任务数 | 工具结果总数 | `tool.result` + oracle 分歧 |
| 辅3 | **CTCT**（完成任务上下文 token） | 完成任务所消耗的模型 input+output token 累计 / 已完成任务数（含乱码 token 与重试成本） | 已完成任务数 | 模型调用计量 |
| 诊断 | **WPS**（绕法命令占比） | 命中已知绕法特征（UTF8前缀 / `powershell -NoProfile` / `python -c` 替代 / `[char]34` / 占位换行 / 分片写）的命令数 / 命令总数 | 命令总数 | `tool.call` 命令特征（§三） |

**读法纪律**：TFPR↑ 且 SFI→0 才算「不再猫鼠」；仅 WPS↓ 而 TFPR 不升 = 可能只是模型换了写法（失败未消失）。**TFPR 用配对检验**（同任务集 pre/post，McNemar），避免把语料难度差误算成收益。

**排除项（显式登记，不入分母）**：BLOCKED（前置/资源/实例不满足）、UNDECIDABLE（观测未发生/器械自检不成立）、DUT 场景内故意长任务（如「停止语义」中的 `sleep`）、非 shell 的模型层价值判断失败。

---

## 二、失败分类表（可行动 + 确定性归因）

归因 = `error_code` ⊕ `exit_code` ⊕ `stderr/stdout` 字节特征 ⊕ 命令文本特征 ⊕ oracle 分歧，全部落 `tool.result`，可事后复算。

| # | 类别 | 判定信号 | 归因方法 |
|---|---|---|---|
| C1 | 命令不存在 | stderr 含 `is not recognized`/`不是内部或外部命令`/`command not found`；exit 9009/127 | 命令首 token 非内置且不在 PATH 探针内 |
| C2 | 语法/引号 | stderr `was unexpected at this time`/`TerminatorExpected`/`字符串缺少终止符`；或输出长度 < 期望且命令含 ASCII `"`（F4） | 命令含未转义引号 + 输出缺字符（非截断） |
| C3 | 路径 | `cannot find the path`/`No such file`/`系统找不到指定的路径`；exit 1/2 | 命令含路径片段 + 目标不存在 |
| C4 | 权限 | `Access is denied`/`Permission denied`/`拒绝访问`；exit 1/5 | 目标路径 ACL/只读 |
| C5 | 编码 | stdout 乱码（mojibake 分 > 阈值）或 `_decode_console` 命中 `mbcs`/`latin-1` 回退；文件回读 UTF-8 失败 / 有 BOM / CRLF（F1/F2/F3） | 字节级：GBK-as-UTF8 模式、BOM `EF BB BF`、行尾 `0D 0A` |
| C6 | 退出码语义 | `exit_code==0` 但 oracle 失败（F6/F7/F8）；或 `%ERRORLEVEL%`/单 `&`/`2>nul` 特征 | **oracle 与工具自报不一致即判 C6**（最高危） |
| C7 | 超时 | typed `error_code=bash_timeout`；或耗时 ≥ 墙 | 直接读 typed 字段 |
| C8 | 输出超限 | 命令长度 >8171（F9，预检）；或 `truncated=True` | 命令 length 预检 + 输出截断位 |
| C9 | 环境缺依赖 | 应存在工具（python/node/git）报 not found | 与 C1 区分：先跑可达性探针 |
| C10 | 模型选错通道 | 应走 `read/grep/glob/list` 却发 bash（或反之） | `tool_name` + 命令文本启发式 + 步骤意图 |

**优先级**：C7/C6/C5 > C2/C3/C4 > C1/C8/C9/C10；一条结果只记首要类，`failure_signals[]` 保留全部命中的原始信号（可多标签复算）。

---

## 三、埋点字段表

采集点：`tool.call`、`tool.result`（现状已存在于 execution.py:2554/2591）、`session`、以及测试专用 `probe`。字段全部 **additive**（不改现有 `{ok,content,error_code}` 回喂结构，execution.py:2586-2601）。

| 字段 | 类型 | 说明 / 隐私 |
|---|---|---|
| `run_id`,`task_id`,`session_id`,`tool_call_id`,`step_id` | str | 关联键 |
| `platform` | enum win32/darwin/linux | 分组 |
| `os_version`,`shell`,`shell_dialect`,`code_page` | str/int | cmd.exe / PS5.1 / PS7 / bash5；936 等 |
| `agent`,`model_id`,`model_version_hash`,`temperature` | str/float | **用于防「模型变聪明」误归因** |
| `build_rev` | str | pre/post 工具构建号 |
| `tool_name` | str | bash/read/grep/glob/list…（C10 用） |
| `command_digest` | str | **sha256，绝不落明文** |
| `command_len` | int | F9 预检 |
| `command_features` | obj | `{has_quote,has_cjk,has_pipe,has_single_amp,has_double_amp,has_ps,has_redirect,has_chcp,chain_count,fragment_count}`（不含内容） |
| `exit_code`,`error_code`,`ok` | int/str/bool | 现状字段透传 |
| `duration_ms` | int | F10 性能归因 |
| `stdout_len`,`decode_enc`,`mojibake_score`,`truncated`,`truncate_reason` | int/str/float/bool | C5/C8；`decode_enc` 记录 utf-8/mbcs/latin-1 哪个命中 |
| `retry_index`,`is_retry`,`prev_failure_class` | int/bool/str | 重试链（MCC/WPS） |
| `failure_class`,`failure_signals[]` | enum/list | §二 |
| `oracle_result`(pass/fail/undecidable) | enum | **仅测试 harness 写入**，生产事件不采集 |

**隐私边界**：生产事件只落 `command_digest`+长度+特征位+长度类统计，**不落明文命令 / 明文 stdout**。为对抗明文泄漏，对 digest 前的原文做密钥正则剔除（`sk-`/`Bearer`/`password=`/`token=`）并截断。运行取证目录（run-scoped）内可存**脱敏后**完整 transcript，但同样禁明文 key。

**分组与对比**：按 `(platform, shell_dialect, agent, model_id, build_rev, task_category)` 聚合；pre/post 用同语料、同 `model_id`/temperature、**交错跑**（pre,post,pre,post…），并以 `build_rev` 标记。**防模型漂移**：① 固定 `deepseek-flash`（§4.13）；② 记录 `model_version_hash`；③ 加 **null-change 对照**（同构建连跑两次）估计基线方差；④ 配对 McNemar，不用非配对比例差。

---

## 四、测试矩阵表

### 4.1 通道 A（单元/集成）— 每个改动点红先证（RED 必先失败，GREEN 才通过）

| 改动点 | RED 断言（现状必失败 / 证明判据非恒真） | GREEN 断言 |
|---|---|---|
| **cwd** | `_run_bash({"command":"pwd","cwd":tmp})` 现状忽略 cwd → 返回仓库根 ≠ tmp → `assert out==tmp` 失败 | 修后 `stdout` 规范化后 == tmp |
| **编码（写文件）** | `bash('echo 中文>f')` 后以 utf-8 读 → `assert text=="中文"` 失败（GBK+尾空格+CRLF，F2） | 修后字节 == UTF-8 无 BOM、LF、无尾空格 |
| **编码（混合链）** | `echo === && powershell ...中文` → `assert "中文" in out` 失败（F3 确定性乱码） | 修后 `mojibake_score==0` 且含「中文」 |
| **截断** | 产出 10MB stdout → `assert content.truncated and len<=CAP` 失败（现状无上限） | 修后 `truncated==True`、`len<=CAP`、`reason=="cap"` |
| **exit code** | `bash('cmd /c exit 7 & echo x')` → `assert exit_code==7` 失败（F7 现状报 0） | 修后语义明确（传播或显式声明不传播）且断言与文档一致 |
| **参数校验** | `_run_bash({"command":"echo hi","cwd":tmp})` 现状**静默忽略**未知参数 → `assert 被拒或生效` 失败 | 修后：合法参数生效，未知/非法参数返回 typed error |
| **向后兼容** | （反证）删掉 `command` 必填后旧调用应仍工作 → 先用 `{"command":"echo hi"}` 断言 `ok==True,exit==0,stdout=="hi"` | 修后旧调用契约不变（纯加字段） |

> 红先证两跑制：RED 跑出 `AssertionError`（证明能红）+ GREEN 正向通过，两跑证据入 run 目录，缺一不算。

### 4.2 跨平台最小集

| 测试 | Windows | Linux | macOS |
|---|---|---|---|
| C5 编码（GBK/936/BOM/CRLF） | **真机必需**（不可仿真） | 不可判定（无 936 语境） | 本机不可判定 |
| C2 引号/多行 here-string | **真机必需**（cmd/PS 语义） | 容器可跑（bash 语义不同，标 dialect） | 本机不可判定 |
| C6 exit-code（`&` vs `&&`, ERRORLEVEL） | **真机必需** | 容器可跑（`&&` 语义） | 本机不可判定 |
| C8 命令长度墙 8171 | **真机必需** | 容器可跑但墙不同（~2MB），标 dialect 差异 | 同 Linux |
| cwd / 截断 / 参数校验 / 兼容 | 容器/CI 可 | 容器/CI 可 | 真机或标不可判定 |
| 进程树 kill（JobObject vs 进程组） | **真机必需** | 容器可跑（进程组） | 真机或标不可判定 |

**平台差异最小集**：行尾 LF/CRLF、shell 选择（cmd/PS/sh）、路径分隔符、默认编码、命令长度墙、进程树终止方式。**跨平台缺失即标「本机不可判定」**，付目标机命令清单（见§八）。

---

## 五、通道 B（MDLT）recipe 设计

唯一入口 `test_entry_adapter.py`；每 run 一个 **run-scoped 唯一证据目录** `test_reports/shell_surface/runs/<run_id>/`，核心证据 `preflight.json`/`time_wall.json`/`result.json` 缺一 → `UNDECIDABLE`。注入 = 真实提示词 → `tool.call` 序列 → 逐环机判；**纯 UI 点选不算通道 B 通过**。

| recipe_id | 场景（提示词驱动真实行为） | P0 preflight | P2 逐环判据 | P3 证据 |
|---|---|---|---|---|
| `shell-cjk-write-readback` | 空仓库里写含 中文/双引号/多行 的文件并回读校验 | 实例/agent/provider/model(`deepseek-flash`)/路由/空沙箱/`shell_dialect` 就绪；资源门 | ①文件存在 ②UTF-8 无 BOM ③内容逐字节等（引号未丢、LF 行数符） ④回读==写入 ⑤`mojibake_score==0` | transcript.jsonl + oracle.json + 文件字节快照 |
| `shell-git-flow` | git init→提交→改文件→看 diff，且判定 diff 内容正确 | 同上 + `git` 可达 | ①init 成功 ②commit 哈希存在 ③改后 diff 含预期行 ④diff 无乱码 | git 命令回放 + diff 原文 |
| `shell-channel-routing` | 让 agent 完成一次 ls/cat/grep 意图，验证是否走正确通道 | 同上 | 判定 `tool_name` 命中 `list/read/grep`（非 bash）或 bash 但命令等价且 oracle 通过；C10 归因 | tool.call 序列 + oracle |
| `shell-mixed-chain-encoding`（可选） | 让任务自然产生「PS 输出 + 其它输出」混合链 | 同上 | 输出 `mojibake_score==0` 且内容含目标中文 | stdout 字节快照 |

判定值：P0 不过→`BLOCKED`；自检不成立（reload 无 timeOrigin 变化 / DOM 锚点 0 / 注入无核侧可检索）→`UNDECIDABLE`；逐环全过→`PASS`；自检成立且有环不过→`FAIL`。

---

## 六、验收门槛表

| 门槛 | 判据（带数字） | 样本/置信 | 本机不可判定时 |
|---|---|---|---|
| E1 TFPR 提升 | 冻结语料 N≥40 任务 × K≥5 跑；配对 McNemar **p<0.05** 且绝对提升 ≥15pp（或达 ≥80% 绝对） | Wilson 95% CI 下限须高于 baseline 点估计 | 标不可判定 + 目标机清单 |
| E2 静默失败归零 | C6/C5(静默子类)/C2(F4) 在矩阵覆盖环境内计数 **=0** | 每类≥3 用例 | 缺环境类标不可判定 |
| E3 MCC 下降 | 重试密集型任务 MCC 降 ≥30% | 同 E1 配对 | 同 E1 |
| E4 CTCT 下降 | 编码/重试任务 CTCT 降 ≥20% | 同 E1 | 同 E1 |
| E5 无回归 | 原应通过的安全用例（exit-code 正确性、向后兼容）**0 回归** | 100% 复跑 | 不可判定 |
| E6 性能不劣化 | 简单命令 P50 时延回归 ≤ +20% | K≥5 | 不可判定 |

**防过拟合**：语料切 **train / holdout**，holdout 冻结且**改后不许编辑**；门槛只在 holdout 上判；不以调参贴合训练集宣称有效。

**「改造无效 / 有害」停手条件**（任一命中即停手、不宣称成功）：
1. 两轮迭代后 TFPR 配对检验不显著；2. 任一安全用例回归或 exit-code 语义变差；3. SFI 上升；4. >5% 任务变 BLOCKED（工具坏了基础路径）；5. 简单命令时延回归 >20%；6. 触发 §4.16 资源/时间墙/崩溃；7. 需靠「只在 UTF-8 环境」「只测单条」「mock 替代真 shell」才能通过。

---

## 七、回归语料维护 + 反假绿清单

### 7.1 语料（`test_reports/shell_surface/corpus/*.yaml`）

条目字段：`id, platform, shell_dialect, intent, command_or_step, expected_post_fix{stdout/exit/file_state}, expected_pre_fix_failure_class, severity, source(field_report|synthetic|golden), added_date, issue_ref, fixed_by_rev`。
维护规则：
1. **每发现一类线上失败，先入语料（source=field_report）再修**；语料集合先于修复提交。
2. **必须含 negative-control 金集**：「本来就该一直通过」的普通命令，防止语料退化成「只测修过的」。
3. 定期从真实 transcript（脱敏）采样新增 **unseen** 用例，进 holdout。
4. 覆盖矩阵 `class × platform`，未覆盖格显式标空（不得默认通过）。
5. 语料 **hash 冻结于 preflight.json**；运行期变更 → `BLOCKED(corpus_mutated)`。

### 7.2 反假绿清单（禁止 + 检测）

| # | 禁止 | 检测方法 |
|---|---|---|
| A1 | BLOCKED/UNDECIDABLE 写成 PASS | 适配器四值强制；无核心证据 `preflight/time_wall/result` → 强制 `UNDECIDABLE`（evidence_write_overlay）；PASS 必须附 red-first 记录 |
| A2 | 只在 UTF-8 环境测 | 记录 `code_page`；编码类用例在非 936/未设编码环境 → `UNDECIDABLE`，不 PASS |
| A3 | 只测单条不测混合链 | 覆盖矩阵强制含 mixed-chain 用例；缺失格标空 |
| A4 | 用 mock 替代真实 shell | 通道B 必须真实 PID/OS/shell 指纹（`proc.pid`、os_version、shell 版本）；mock 仅限通道A 单元层 |
| A5 | 只跑一次不复跑 | 率类指标 K≥3；单跑只允许确定性单测且标「单跑未复跑」 |
| A6 | 超时写成空结果/False/PASS | typed `bash_timeout` 必须映射 FAIL/UNDECIDABLE；断言 `not(exit_code is None and verdict==PASS)` |
| A7 | 以模型自述「成功」为证据 | oracle 只认文件字节/DB/进程退出码；禁止解析模型文本判绿 |
| A8 | 挑易弃难缩分母 | 分母 = 冻结语料全部被尝试任务；发布 manifest 计数；McNemar 用全部配对 |
| A9 | `exit_code==0` 当成功 | 成功定义 = oracle；显式断言 SFI 覆盖静默类 |
| A10 | 看完结果改语料 | preflight 冻结语料 hash；改动 → `BLOCKED` |
| A11 | UI 点选冒充通道B | recipe 须有注入 + `tool.call` 证据；纯 UI 判「非通道B」 |
| A12 | 静态推断冒充跨平台实测 | 无目标机 → 本机不可判定 + 目标机命令清单 |

---

## 八、落地顺序（先测量，后改）

| 阶段 | 动作 | 门 / 回退点 |
|---|---|---|
| **P0 基线** | 冻结语料 + 加采集（**additive，仅新字段，不改回喂/行为**）；跑 baseline K 次 | 采集本身红先证（字段确实落账）；回退=删字段即可 |
| **P1 红先证** | 为每个改动点写 RED，在**现状代码**上跑出 `AssertionError` | **无 RED 不许写 GREEN** |
| **P2 单点改** | 按序：cwd → 编码归一 → 截断上限 → exit-code 语义 → 参数校验；每次一点，各自 RED→GREEN + 冻结语料 before/after | 每点独立分支；CI 失败即回退该点 |
| **P3 验证** | holdout + 通道B + 反假绿审计（A1–A12）→ 人类 [V] | 任一停手条件命中即停 |

**顺序理由**：measurement 依赖的 `tool.result`（ok/content/exit_code/error_code）已存在，故基线可在零行为变更下建立；先有可复算基线，后续每点改动才有配对对照，避免「改完再补测」把功劳与噪声混一起。

**目标机可执行命令清单（本机不可判定时交付）**：
```powershell
# Windows 真机（cmd/PS5.1 语义、936、8171 墙、JobObject）
python test_reports/shell_surface/run_corpus.py --platform win32 --dialect cmd.exe --k 5
# Linux 容器（exit-code / cwd / 截断 / 兼容；标 dialect=bash5）
docker run --rm -v "$PWD:/w" -w /w python:3.12 python test_reports/shell_surface/run_corpus.py --platform linux --dialect bash5 --k 5
# 通道B（唯一入口）
python test_reports/_harness/test_entry_adapter.py --recipe shell-cjk-write-readback --evid-dir test_reports/shell_surface/runs/<run_id>
```

---

## 九、三段交接

- **(1) 工程过程**：读现状（builtin_tools `_run_bash`/`_decode_console`、execution 回喂、失败手册 F1–F11、adapter 契约）→ 设计指标/分类/埋点/矩阵/门槛/语料/反假绿/顺序。
- **(2) 交接状态**：本方案稿 **已闭合（设计层）**；**未执行**（无实测数字）。所有门槛数字待 P0 基线产出后由人类 [V] 校准。
- **(3) 最终结果**：产出本稿 1 份；红线 = 「成功由独立 oracle 判定、静默失败单列、跨平台缺失即不可判定、无 RED 不许 GREEN」。
- **未闭合项**：① 真实 baseline 数值（需执行 P0）② 目标机（mac/Linux 真机）可用性 ③ 门槛阈值需人类校准。
