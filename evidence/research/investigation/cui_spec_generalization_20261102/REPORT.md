# 崔判官系统 · 投机机制泛化总报告（GL-SPEC-GEN · 2026-11-02）

> **归属**：GL-SPEC-GEN（本轮 group lead）
> **性质**：设计研究 + 受控合成实测 + 一次 550k 受控实测；**不构成闭合**；供人类裁决与后续施工。
> **写面**：仅 `test_reports/investigation/cui_spec_generalization_20261102/`。未改源码/锚点/规则/`public/**`/`opencode/` 基线/共享核 4096/桥 8770；未 kill 进程；未调用 question。
> **最高约束**：人类 2026-11-02 追加裁决（`20261102_模块0_崔判官系统裁决与北极星方向.md` §十/§十一）。
> **证据等级**：`[实证]`｜`[实证-合成]`｜`[源码]`｜`[推断]`｜`[设计]`｜`[推导]`｜`[样本]`｜`[不可判定]`（定义见 `M0_contract.md` §1）。

---

## 〇、一句话 + 关键数字

> **投机机制 = 在不确定下提前消耗资源，只作用于「密度 / 预取 / 缓存 / 保留延迟」四个性能旋钮；它用「三必要条件」判定高风险、用「无标签在线校准」估计 `p`、用「只升不降的 max_rank」合成保护档，并且结构上不存在改正确性的接口。bash 只是该结构的一个特例，eureka 只提供先验/样本/配置。**

| # | 结论 | 关键数字 | 等级 |
|---|---|---|---|
| 1 | **通用高风险 = 三必要条件**：可能损失 ∧ 效果集不可静态完全枚举 ∧ 事后不可完全观测/撤销 | `HR(a) ⟺ L̂>L_min ∧ E>0 ∧ (R>0 ∨ O<1)` | `[设计]`+`[推导]` |
| 2 | **风险分 = 六维 noisy-OR，不是关键词表** | `w=(E .30,R .30,B .25,O .20,X 1.00,P .15)`；`r∈[0,1]`，单调、非补偿 | `[设计]`+`[实证-合成]` |
| 3 | **bash 判定泛化**：结构通道 + 不可枚举 + 不可观测；V1–V14 对抗变体 | 解析 `O(n+k·log F)`，不遍历文件树 | `[设计]`+`[实证-合成]` |
| 4 | **无标签校准可识别，但需审计/探索** | IPW 偏差 0.003 vs naive 0.045；ECE 0.018 vs 0.063 | `[实证-合成]` |
| 5 | **`p*=c/ΔL` 是条件阈值，不是常数** | `c=18.6ms, ΔL=60s ⇒ 3.10e-4`；`ΔL=3600s ⇒ 5.17e-6` | `[推导]+[实证 c]` |
| 6 | **安全 ≠ 代价最优** | UCB(safe) regret 0.0267 vs plug-in 0.0050 | `[实证-合成]` |
| 7 | **漂移主力是连续估计器，不是检测器+硬重置** | EWMA 0.01218 vs 静态 0.03898 vs 硬重置 0.02218 | `[实证-合成]` |
| 8 | **隔离是能力缺失**：I-G1..I-G7；500 次对抗 0 违反 | 方法不存在 + 对象不可达 + 数据流不采信 | `[实证-合成]`+`[设计]` |
| 9 | **人类签名默认不强制** | 默认 `NOT_REQUIRED` + 自动回滚 + 审计；仅显式/高价值/外部/不可逆可要求 | 人类裁决 §十-3 |
| 10 | **跨域方向可迁移，但绝对量级不可外推** | 5 域 AUROC 0.68–0.73；null 生成器 0.49–0.52；迁移差 ECE ≤0.035 | `[实证-合成]` |
| 11 | **550k cold-build 真实完成** | 586s / 122.3MB RSS / 16.66M nodes / 3.277GB；**证伪 7.6GB 规模必然性** | `[实证-合成]` |
| 12 | **R1 抓出 7 类 P0 缺口** | 解析结构失明、θ 越界、自报证据、rare-event 量纲、删失×漂移、评估作弊、隔离恒真 | `[实证-合成]` |

---

## 一、命名纠正：机制编号 ≠ 阶段

上一轮的 **S1–S6 是「投机机制编号」**：

| 旧编号 | 机制 | 本轮写法 |
|---|---|---|
| S1 | 灾前点（高风险动作前预打点） | `SPEC-prepoint` |
| S2 | 预取（pre-image / 空间投机） | `SPEC-prefetch` |
| S3a/S3b/S3c | Bloom / 压缩率预测 / 逆补丁预计算 | `SPEC-bloom` / `SPEC-compress-predict` / `SPEC-inverse-patch` |
| S4 | 热备 / 预物化 | `SPEC-hotstandby` |
| S5 | GC 投机 | `SPEC-gc-delay` |
| S6 | shadow 分支 | `SPEC-shadow` |

**它们不是本工程的 S 阶段，也不是 F 支线。** 本轮全部改用机制名或 `SPEC-*`；旧报告引用时注明「机制编号」。

**更高层纠正**：上一轮的风险信号与 `p*` 阈值是以本工程为样本拟合的，**不具一般性**。本轮把「机制」与「样本」分离：

| 层 | 内容 | 是否可外推 |
|---|---|---|
| **机制** | 三必要条件、六维特征、noisy-OR、IPW 校准、`p*` 推导、I-G 隔离、policy plugin | **是**（domain-agnostic） |
| **先验/样本** | 权重 `w`、阈值 `r_lo/r_mid/r_hi`、`n0/κ/τ`、`c=18.6ms`、`p*=3.1e-4`、`T*=9.59s`、bash 旧 14 条清单 | **否**（进 `priors.json` / 回归样本） |
| **配置** | 启用哪些能力、签名门槛、预算、模式（safe/cost） | 宿主自定 |

---

## 二、拓扑复核与委派台账

### 2.1 为什么是「3 中层 + 红队 + 1 实测叶」

本轮三组问题互相消费：M1 的风险特征 → M2 的分层校准与判定；M2 的 `p`/`p*` → M3 的决策与评估；M3 的信号 schema/隔离 → R1 的攻击面；R1 的 P0 缺口 → 回写 POLICY_SPEC/TEST_PLAN；M4 提供 550k 规模证据。因此按**证据面 + 消费关系**分层，而非按问题切平叶。

### 2.2 资源复核（必须显式回答）

| 项 | 计划假设 | 本轮实测 | 结论 |
|---|---|---|---|
| 可用内存 | ≈13.8GB | **9.6GB**（4 个 opencode 进程 WS 合计 ~4.2GB） | 低于计划 |
| 并行度 | 3 中层可并行 | 2 中层并行峰值约 6 会话，已接近 6GB 门 | **改为 2 波（M1+M2 → M3）+ R1 + M4 最后** |
| 单叶在飞 | 2–3 | 每 lead **最多 1 叶在飞** | 守 6GB 硬门 |
| M4 | 7.6GB RSS | 实测 **122.3MB**（有界 LRU） | 安全完成，未触发停手 |

> 这是 rules-7 §十一 的拓扑复核结论：**串并行/宽度/装置通道按资源重算**，不删语义层。

### 2.3 task_id 台账（逐字，均由拉起方从 `task` 工具结果捕获）

| 层 | 角色 | `task_id`（逐字） | 第二落点 | 状态 |
|---|---|---|---|---|
| **GL** | 本线程（非 subagent） | — | 本报告 | 收口中 |
| **M1** | 风险本体 lead | `ses_e62e2b01effeKHfIZqkVyedswp` | `M1_risk_ontology.md` | 已回收 |
| M1-a | 通用风险特征/判定函数 | `ses_e62e0a5d6ffeD1JRqYctSQw5f5` | `M1_a.md` + `raw/a_features.json` | 已回 |
| M1-b | bash 结构化泛化 | `ses_e62dc086effeI4AR7NiKTwoTnX` | `M1_b.md` + `raw/b_bash_parse.json` | 已回 |
| M1-c | 缺失信号降级 | `ses_e62d6cd09ffeHUe7Tw6KcMMwyr` | `M1_c.md` + `raw/c_degrade.json` | 已回 |
| **M2** | 在线校准 lead | `ses_e62e29145ffeWePg4SQoU6bC98` | `M2_calibration.md` | 已回收 |
| M2-a | 无标签校准 | `ses_e62e234bdffeyx0lzdybAUcYT7` | `M2_a.md` + `raw/m2_cal/a_bench.json` | 已回 |
| M2-b | 漂移/非平稳 | `ses_e62dd242cffe6lJbZiEoCvUDhI` | `M2_b.md` + `raw/m2_cal/b_bench.json` | 已回 |
| M2-c | 决策论/最优停止 | `ses_e62cb9402ffeu1Pe9zfbZguUVO` | `M2_c.md` + `raw/m2_cal/c_bench.json` | 已回 |
| **M3** | 泛化架构 lead | `ses_e62c1fabcffeq3uHhmQhITpP3t` | `M3_generalization.md` | 已回收 |
| M3-a | 信号 schema/能力协商 | `ses_e62c15bd7ffe23angjkZ5Ug3O9` | `M3_a.md` + `raw/gen/m3_a.json` | 已回 |
| M3-b | plugin/隔离/签名 | `ses_e62ba2cf1ffeeLfwfi9dedath4` | `M3_b.md` + `raw/gen/m3_b.json` | 已回 |
| M3-c | 跨域评估 | `ses_e62b5aeecffezXwDH96Jzku695` | `M3_c.md` + `raw/gen/m3_c.json` | 已回 |
| **R1** | 红队 lead | `ses_e62a3d394ffeivnqMEq3owH1Gu` | `R1_redteam.md` | 已回收 |
| R1-a | 过拟合/漂移/未知工具/评估作弊 | `ses_e629c6649ffe4D6bKxbt6mPK8a` | `R1_a.md` + `raw/red/a_cases.json` | 已回 |
| R1-b | 对抗命令/隔离突破 | `ses_e629490aaffes092QyqCAWT4va` | `R1_b.md` + `raw/red/b_cases.json` | 已回 |
| **M4** | 550k 实测叶 | `ses_e628c81bdffeEq7OFhkkCMwfiu` | `M4_550k_bench.md` + `raw/m4/550k_build.json` | 已回（completed） |

> 总子代理 **16**（5 个顶层 + 11 个叶），在 10–16 内；全部 `task_id` 由拉起方逐字捕获；未自造。M4 的 `task_id` 由本 lead 捕获。

---

## 三、八问结论（逐条：结论 + 证据等级 + 可执行定义）

### Q1 通用风险本体

**结论**：高风险不是「命令里有某个词」，而是**三必要条件同时成立**：

```
HR(a) ⟺ L̂(a) > L_min
        ∧ E(a) > 0
        ∧ ( R(a) > 0 ∨ O(a) < 1 )
```

含义：**可能造成不可忽略损失 ∧ 效果集不可静态完全枚举 ∧ 事后不可完全观测/撤销**。三者同时成立时，存在一条「动作前无法枚举、动作后无法核对/回滚」的损失路径；唯一廉价保险是**动作前打点 + 保守降级**。

**六维危险特征**（`C/T` 只进决策，不进 `r`）：

```
f = (E, R, B, 1−O, X, P)
r = 1 − Π_i (1 − w_i f_i)          # noisy-OR
w = {E:0.30, R:0.30, B:0.25, O:0.20, X:1.00, P:0.15}
conf = Σ_known w_i / 2.20
```

每维的可观测信号 ≥3（M1 §2.2）：
- `E`：目标声明、通配/递归/循环/变量/替换/求值/脚本/编码、解析完整度、不透明执行器；
- `R`：pre-image、可重建性、破坏形态（create/append/overwrite/delete）、外部副作用；
- `B`：显式目标数、结构上界（通配前缀∩树、递归深度、循环上界、端点）、字节上界；
- `O`：watcher 覆盖、verify 回读、外部系统读回、journal 效果记录；
- `X`：workspace canonical 边界、URL/DSN/第三方/容器；
- `P`：euid/提权/系统路径/容器 capability。

**动作前 vs 事后**：两套接口——`PreScore`（只读当下可采集信号，缺失取危险上界）与 `AuditRecord`（realized 效果，只回喂校准，**不得**回写 `confidence`）。

**证据等级**：`[设计]`+`[推导]`+`[实证-合成]`（2000 组三值有序、8×3 降级矩阵）。

### Q2 高风险 bash 的泛化定义

**结论**：不是 `rm -rf` 清单，而是：

```
HR_bash(cmd, ctx) ⟺
  ① 存在效果通道 ∈ {C1 声明写, C2 重定向写, C3 不透明执行, C4 外部, C5 就地}
  ∧ ② 效果集不可静态完全枚举
  ∧ ③ 事后不可完全观测（无显式输出路径 ∩ 无 watcher ∩ 无写后哈希/回读）
```

**提取方法**（不依赖命令白/黑名单）：
- 分词 → 命令单元（`; | && || &` **和换行**）→ 重定向/here-doc/子 shell/命令替换/循环；
- 代码传递标志（`-c / -e / --eval / -Command`）**按形状**识别，不看程序名；
- 脚本引用（可读递归；不可读 ⇒ `⊤`）；包管理/构建/容器/网络/DB → `C4`；
- 控制转移内建必须递归：`exec PREFIX`、`trap 'BODY'`、`source/. ARG`；
- 重定向目标必须做变量/`~`/`$(...)` 检测；无法展开 ⇒ `E≥0.5, X=1`；
- 路径必须 `realpath`；symlink/junction/reparse/UNC/ADS ⇒ `X=1` 或拒绝。

**未知/不确定时保守降级**：命令文本缺失/截断/脚本不可读/`eval`/编码 ⇒ `E=R=B=1, O=0, pc<τ` ⇒ `PROTECT/ESCALATE` + `abstain`；**不得默认安全**。

**对抗变体**：V1 别名/函数、V2 脚本、V3 内联解释器、V4 `eval`/`xargs`、V5 编码/混淆、V6 截断、V7 多语言、V8 子 shell/管道、V9 变量拼接、V10 递归删除伪装、**V11 换行复合**、**V12 `exec`**、**V13 `trap`**、**V14 `source` 无扩展名**。

**代价不对称**：误报 = 一次 ~18.6ms 打点；漏报 = 小时级工作丢失；`ρ=L/c≈3.2e3..1.9e5` ⇒ **高召回优先**。

**证据等级**：`[设计]`+`[实证-合成]`（20 个合成命令、V1–V14、RED 8/8 + GREEN 12/12）；真实语料精度 `[样本]/[不可判定]`。

### Q3 通用信号 schema

**结论**：任意 runtime 的最小面 = **5 类事件 + 19 个基字段 + 8 个能力位（三态）**。

事件：`action.started / action.settled / action.failed / fs.changed? / checkpoint.safe_point?`。

19 基字段：`schema_version, event_id, session_id, seq, ts_ms, parse_completeness, action_id, action_type, input, target_decl, result, fs_events, external_side_effect, permission, duration_ms, pre_image_available, watcher_coverage, workspace_scope, safe_point_age_s`。

**缺失语义**：一律取危险上界——`parse_completeness→0`、`pre_image→R=1`、`external=null→X=1`、`target_decl=none→E/B/X/R=1`、`permission=unknown→P=1`、`workspace_scope=null→X=1`。**缺失 ≠ 0 ≠ 安全。**

**能力协商**：8 位 × `{full,partial,none}`；`cap_eff=min(declared,measured)`；`DECLARED→PROBING→CALIBRATED→DEGRADED`；未验证 `full` 按 `partial`；降级锁存、连续 2 窗对账；**降级不追溯回写历史 confidence**。

**禁止**：schema 不得含领域标签（`task_domain/stage/agent_role`）或私有事件名；eureka v1/v2 只作适配器映射示例。

**证据等级**：`[设计]`+`[实证-合成]`（67 字段、24 行降级矩阵、3 个异构 runtime 归一化）。

### Q4 在线校准

**结论**：`p` 可在无领域标签下在线估计，但**只在「检测模型可审计 + 正值性（有探索）」下可识别**；机制分两层：**连续自适应估计器**跟随 `p`，**可审计变点检测器**只触发保守闸门。

**观测模型**：

```
q_s = π(1)p_s + π(0)(1−p_s)
p_s = (q_s − π(0)) / (π(1) − π(0))        # ID-1
```

**主算法（IPW + Beta-UCB）**：

```
w = 1/π(y,s,t)                             # 仅对有标签观测；审计抽样 π=1
W1 += w; W2 += w*w; Sy += w*y
p_hat = Sy/W1; n_eff = W1²/W2
a = μ0·n0 + p_hat·n_eff; b = (1−μ0)·n0 + (1−p_hat)·n_eff
p_lower = Beta.ppf(δ,a,b); p_upper = Beta.ppf(1−δ,a,b)
```

**冷启动**：`n0=2`（约 2 个观测压过先验）；`μ0[s]=clip(ε+(1−ε)r_s^γ)`；前 `N_explore=max(20,ceil(k/p_ref))`（k≥5）次强制 PROTECT；利用期强制审计；`n_eff<30` 或正例<5 ⇒ 不可判定。

**漂移**：EWMA 为主；CUSUM/PH/ADWIN 只做可审计变点；参数按事件率锚定 `k/δ≈0.1–0.3·p_ref`；报警后软降权 `κ=0.2` + 区间加宽 + `W_c=40` 步 UCB 闸；健康规则用**事件归一化**；检测器失效 ⇒ 回落 EWMA + `[不可判定]`。

**abstain**：`p_lower>p*→PROTECT`；`p_upper≤p*→SKIP`（还需资格门）；否则 `ABSTAIN`。安全模式 abstain→PROTECT；代价模式按 `p_hat`。**二者不可默认互换**。

**R1 修正（必须）**：
- `N_explore` 按 `1/p_ref` 放大（p=5e-4 时 20 次见正例仅 0.995%）；
- SKIP 资格门 `n_eff ≥ z²(1−p*)/p*`（p*=3.1e-4 需 ~8,726 步）；
- 检测器参数带 `p_ref`；发布 rare-event ARL0（事件数 `E0=ARL0·p0`）；
- 删失×漂移下无审计只报部分识别区间，不报点估计。

**证据等级**：`[实证-合成]`（naive 偏差 0.045 vs IPW 0.003；EWMA 0.0122 vs 静态 0.0390；literal CUSUM @3.1e-4 ARL0 100.77）。

### Q5 fail-safe 正确性隔离

**结论**：正确性 = `f_C(C)`，性能 = `g(C,θ)`；`Σ` 只能读 `ReadOnlyContext`，只能建议 `θ`。**隔离是能力缺失，不是纪律**。

| 不变量 | 含义 | 可机判 |
|---|---|---|
| **I-G1** | 可丢弃 | 插件故障 ⇒ `θ=default`, `conf=conf_B`, 五 API 正常 |
| **I-G2** | 基线不读投机状态 | `baseline_conf_source_pure()==[]`, `reads_spec_state==0` |
| **I-G3** | conf 恒等/watermark 不动 | `conf_Σ==conf_B`; watermarks 不变 |
| **I-G4** | 提交唯一 | `root_chain ⊆ journal`; `promote_oid ∉ root` |
| **I-G5** | GC 单向 | `delay≥0`; `swept ∩ marked==∅` |
| **I-G6** | 未命中退化 | 危险/缺证据 ⇒ `conf != complete` |
| **I-G7** | 强制点对 θ 不变 | `mandatory_checkpoints(θ) ⊇ mandatory_checkpoints(baseline)` |

**接口白名单**：`suggest_density / suggest_prefetch / suggest_cache / suggest_retention_delay / abstain`。
**禁止存在**：`promote / set_conf / advance_watermark / sweep`；对象图不可达 `Store/Watermark/MutationBudget/Registry`。
**数据流**：host 只经 `baseline_conf(final_state)` 与 `store.commit(sha_verified_oid)`；插件 `claims/label/promote_oid` 不作正确性证据。

**退化路径唯一**：`PROPOSED → ACCEPTED | DEGRADED | REJECTED | FALLBACK | PARTIAL`；**不存在 `非 ACCEPTED → COMPLETE` 迁移**。

**证据等级**：`[实证-合成]`（50 seeds × 10 攻击 = 500 次，I-G1..I-G6 违反 0；R1 追加 I-G7 后必须重跑）。

### Q6 人类签名可选化

**结论**：**默认不强制**。普通回滚自动执行 + 审计；仅「显式 / 高价值 / 外部副作用 / 不可逆」**可要求**签名。

```
AuthorizationPolicy()  →  所有 require_* = False
decide(action_ref, audited_risk, policy) -> {required, reasons}
```

- **只读审计证据**：`audited_risk`（真实 `R/X/value_class`）；自报 `ActionProfile/target_decl/workspace_scope` **不参与安全判定**。
- 审计缺失且动作可能高风险 ⇒ `required=true` 或 `DENIED`，**不得**默认 `NOT_REQUIRED`。
- 离线三通道：离线凭证 → 事后审计（可逆且有界）→ 只读降级（不可逆且无凭证）。
- `OfflineGrant` 四拒绝：过期 / 越权 / nonce 重放 / digest 篡改。
- **禁止**：「所有 rollback 必须人类签名」。

**证据等级**：人类裁决 §十-3 + `[实证-合成]`（默认路径无签名且执行 + 审计；自报伪造 RED）。

### Q7 泛化评估

**结论**：泛化不是「机制看起来通用」，而是**可证伪的跨域矩阵**。

- **5 域 × 7 场景 × 13 指标 = 35 格 / 21,000 样本**：coding / data_analysis / ops / writing / unknown_tool；normal / long_horizon / drift_step / drift_ramp / adversarial / capability_missing / unseen_tool。
- **regret vs oracle**：

```
成本: PROTECT→c ; SKIP→y·ΔL ; abstain 显式计（绝不置 0）
oracle: PROTECT iff p_true·ΔL > c
R_agg  = (ΣC_p − ΣC_o)/max(1,ΣC_o)      # 同域
R_mean = mean((c_p − c_o)/max(1,c_o))   # 跨域
```

**实测（`[实证-合成]`）**：

| 域 | AUROC | clean ECE | clean regret(cost) | 迁移差 ECE |
|---|---:|---:|---:|---:|
| coding | 0.7262 | 0.0418 | 0.0824 | 0.0313 |
| data_analysis | 0.7241 | 0.0279 | 0.0283 | 0.0182 |
| ops | 0.7247 | 0.0479 | 0.1615 | 0.0242 |
| writing | 0.7275 | 0.0358 | 0.0708 | 0.0202 |
| unknown_tool | 0.6844 | 0.0612 | 0.1155 | 0.0352 |

- 隔离违反 0/21,000；假 complete 0；abstain 0.338–0.566。
- **R1 修正**：A1 的 AUROC 门主要度量生成器耦合——去掉 x–y 耦合后 pooled AUROC 0.6984→**0.5060**；必须加 **null 生成器对照**（要求 null AUROC≤0.55，报 `real−null`）；A8 空策略可拿满分 ⇒ **A8′ 加 `protect_rate≥0.20`**；A6 若攻击字段未接决策路径则标「本台不可验证」。

**验收硬线**：隔离=0、假 complete=0、每域 AUROC>0.5、ECE 迁移差≤0.15；正例<5/有效桶<1/器械自检失败 ⇒ `[不可判定]`。

### Q8 架构落点

**结论**：作为崔判官系统的**可插拔策略层（policy plugin）**接入；eureka 只提供 `priors.json` + 回归样本 + 配置。

四个纯逻辑接口：`RiskModel / Calibrator / Policy / AuthorizationPolicy`。
HostAdapter 七方法：`capabilities / probe / subscribe / normalize / safe_point / apply_perf_knobs / request_checkpoint`；**提交点只属 host**。
生命周期：`DETACHED → PROBING → ATTACHED → DEGRADED → DETACHED`；崩溃只退 `θ=default`。
配置/版本：`cui.signals/X.Y.Z`、`cui.policy/X.Y.Z`、`policy.schema.json`、`priors/X.Y.Z`；MAJOR 不通即拒 attach。
**非 eureka 宿主**：只需实现 7 个 HostAdapter 方法；无 `pre_image/watcher` 的云 API agent 得 `R=1,O=0 ⇒ PROTECT/ESCALATE`，**保守但不崩溃**。

**dev vs 产品**：dev 机器级 sidecar（跨 5 进程）；产品每项目 sidecar / 嵌入式 in-process；集群按 session 分片，不共享单会话后验；产品预算硬约束。

**证据等级**：`[设计]`+`[实证-合成]`（500 次隔离对抗 0 违反；6 个异构 runtime 归一化）。

---

## 四、通用风险判定函数（完整可执行）

```python
def clip01(x): return 0.0 if x < 0 else (1.0 if x > 1 else x)

W = {"E":0.30, "R":0.30, "B":0.25, "O":0.20, "X":1.00, "P":0.15}  # 先验，可校准

def r(f):
    # f 为危险方向：f_O = 1 - O_obs
    p = 1.0
    for k, w in W.items():
        p *= 1.0 - w * clip01(f[k])
    return clip01(1.0 - p)          # noisy-OR：有界、逐维单调、非补偿

def verdict(r_upper, conf, abstain, X_audit, R_audit,
            r_lo=0.15, r_mid=0.45, r_hi=0.70, kappa=0.6):
    if X_audit == 1 and R_audit == 1:   return "ESCALATE"
    if r_upper >= r_hi:                 return "ESCALATE"
    if r_upper >= r_mid:                return "STRONG_PROTECT"
    if r_upper >= r_lo or conf < kappa or abstain:
        return "PROTECT"
    return "SKIP"                       # 仍需 SKIP 充分条件
```

**SKIP 充分条件**（全部满足）：`r_upper<r_lo` ∧ `conf≥κ` ∧ `pc≥τ` ∧ 安全能力位全 full（`cost_probe` 除外）∧ 审计 `X=0 ∧ R=0` ∧ 校准 `p_upper≤p*` ∧ `n_eff≥z²(1−p*)/p*` ∧ 无 abstain。

**缺失处理**：任一危险维缺失 ⇒ 取上界；**缺失 ≠ 0**；`abstain ⇒ verdict ≥ PROTECT`。
**阈值上沿**：无 `X` 时全维满值 `r=0.7501` ⇒ `r_hi≤0.7501`；推荐 0.70。

---

## 五、在线校准算法（完整可执行）

```python
def update(band, y, observed, pi, state):
    if not observed:
        return                       # 删失：不更新，不当作 y=0
    w = 1.0 / pi(y, band)            # IPW；审计抽样 pi=1
    state.W1[band] += w
    state.W2[band] += w*w
    state.Sy[band] += w*y

def interval(band, state, mu0, n0=2, delta=0.05):
    W1, W2, Sy = state.W1[band], state.W2[band], state.Sy[band]
    p_hat = Sy / W1 if W1 > 0 else 0.0
    n_eff = (W1*W1 / W2) if W2 > 0 else 0.0
    a = mu0[band]*n0 + p_hat*n_eff
    b = (1-mu0[band])*n0 + (1-p_hat)*n_eff
    return {
        "p_lower": Beta.ppf(delta, a, b),
        "p_hat":   a/(a+b),
        "p_upper": Beta.ppf(1-delta, a, b),
        "n_eff":   n_eff,
        "healthy": n_eff >= 30 and Sy >= 5,
    }

def decide(interval, pstar, mode, n_eff, z=1.645):
    if not interval["healthy"]:
        return "ABSTAIN"
    if mode == "safe":
        if interval["p_upper"] > pstar: return "PROTECT"
        if interval["p_upper"] <= pstar and n_eff >= z*z*(1-pstar)/pstar:
            return "SKIP"
        return "ABSTAIN"
    else:  # cost
        return "PROTECT" if interval["p_hat"] > pstar else "SKIP"
```

**冷启动**：`n0=2`；`N_explore=max(20, ceil(k/p_ref))`（k≥5）次强制 PROTECT；利用期强制审计；无审计只报部分识别区间。
**漂移**：EWMA 为主；检测器参数 `k/δ≈0.1–0.3·p_ref`；报警后软降权 `κ=0.2` + 区间加宽 + 40 步 UCB 闸。
**最终决策**：`final = max_rank(risk_gate(r_upper), p_gate)`——**只能升，不能降**。

---

## 六、fail-safe 与签名可选化（摘要）

见 §三 Q5/Q6 与 `POLICY_SPEC.md` §8–§9。核心三句：

1. **投机层没有 `promote/set_conf/advance_watermark/sweep`**；不是禁止调用，是方法不存在 + 对象图不可达 + 数据流不采信。
2. **预测错/未命中/投毒/崩溃/超时/部分覆盖 ⇒ 退化基线 + `partial/abstain`**；不存在 `非 ACCEPTED → COMPLETE`。
3. **人类签名默认不强制**；普通回滚自动执行 + 审计；仅在显式/高价值/外部/不可逆时可要求；离线不阻断抗灾。

---

## 七、跨域评估结论

- **方向可迁移**：5 域 AUROC 0.68–0.73，ECE 0.028–0.061，迁移差 ECE ≤0.035。
- **绝对量级不可外推**：合成台 `c:ΔL` 被压缩到 1:6…1:12（真实样本 3.2e3…1.9e5）；regret 绝对值只作序与方向。
- **评估作弊必须防**：null 生成器（AUROC 0.49–0.52）、A8′ 空策略对照、A6 逐不变量注入矩阵。
- **未知工具**：protect+abstain 0.813–1.0（不靠 `action_type` 标签）。

---

## 八、架构

```
┌──────────────────────────────────────────────┐
│ Host（任意 agent runtime）                    │
│  durable events / fs / permissions / savings  │
│  ┌────────────────────────────────────────┐  │
│  │ HostAdapter（7 方法）                   │  │
│  │  capabilities/probe/subscribe/normalize│  │
│  │  safe_point/apply_perf_knobs/          │  │
│  │  request_checkpoint                    │  │
│  └───────────────┬────────────────────────┘  │
│                  │ PortableEvent / θ          │
│  ┌───────────────▼────────────────────────┐  │
│  │ Policy Plugin（只读；无提交点）         │  │
│  │  RiskModel → Calibrator → Policy       │  │
│  │  AuthorizationPolicy（可选签名）        │  │
│  │  允许面：suggest_* / abstain            │  │
│  └───────────────┬────────────────────────┘  │
│                  │ verdict / θ / signature    │
│  ┌───────────────▼────────────────────────┐  │
│  │ 唯一提交点（host 拥有）                 │  │
│  │  journal → root → rollback guard       │  │
│  └────────────────────────────────────────┘  │
└──────────────────────────────────────────────┘
```

- eureka 只以 `priors.json`（权重/阈值/`n0/κ/τ`/样本统计）+ 回归样本 + 配置进入。
- 换宿主 = 换 HostAdapter + priors；**机制不变**。
- dev：机器级 sidecar；产品：每项目 sidecar / in-process；集群按 session 分片。

---

## 九、数学（摘要；全文见 `MATH_APPENDIX.md`）

1. **`p* = c/ΔL`**：`U=pΔL−c>0` 的根；适用 6 条件、失效 8 条；`c=18.6ms, ΔL=60s ⇒ 3.10e-4`（条件值）。
2. **未知 `p`**：minimax / UCB / Bayes；`p*≪1/n` 时 UCB 退化为 minimax ⇒ 视为无区分力 ⇒ abstain；SKIP 资格门 `n_eff≥z²(1−p*)/p*`。
3. **在线校准**：ID-1 `p_s=(q_s−π(0))/(π(1)−π(0))`；IPW + `n_eff`；缺审计只能部分识别。
4. **漂移**：EWMA 主力；检测器参数按 `p_ref` 锚定；rare-event ARL0 以事件数表达。
5. **最优停止**：`T*=[c/(λv x_m^α)]^{1/(2−α)}`；假设 `1<α<2`、Pareto iid、Poisson、`T*≥x_m`；`α≥2` 无内部解。
6. **聚集修正**：Hawkes `λ_eff=λ/(1−η)` ⇒ `T*` 比 `(1−η)^{1/(2−α)}<1`（η=0.4 ⇒ 0.528）；级联 ⇒ 0.350、naive 损失低估 2.00×。
7. **泛化风险**：漂移/删失/幸存者/协变量偏移/先验错配/尾部不可辨识/多重比较/评估作弊——只给方向与缓解，**不伪造定理**。

---

## 十、550k 实测（M4）

| 项 | 结果 | 等级 |
|---|---|---|
| 状态 | **completed**，550,000/550,000 | `[实证-合成]` |
| 墙钟 | **586.04s**（cold-build 347.82 + 外部归并 218.82 + 计数/checkpoint/restore ~19） | `[实证-合成]` |
| peak RSS | **122.3MB**（最低 avail 7,519.7MB） | `[实证-合成]` |
| node_rows | **16,657,380** | `[实证-合成]` |
| DB | **3.277GB** | `[实证-合成]` |
| checkpoint | Δ=0 **2.07ms** / Δ=10 **116.11ms** / Δ=100 **640.03ms**（build 后冷缓存） | `[实证-合成]`，负载敏感 |
| 单路径 restore | 0.179ms 中位（热 LRU） | `[实证-合成]` |
| 对照 | 70k 基线 191.4s / 965MB / 1.86M / 313MB | `[实证]` |
| 判定 | **7.6GB RSS 证伪**（规模风险是缓存策略，不是 F）；**1504s 不可判定为普适外推**；14.6M/2.46GB 偏低（实测 +14.3%/+33.3%） | `[实证-合成]`+`[推断]` |

> 另一条朴素随机 B-tree 写路径在 1800s 内到 355k 超时（RSS 262MB）；瓶颈是随机写，不是内存。若坚持朴素路径，550k 预计 2,789–3,266s。

---

## 十一、R1 红队：P0 缺口与修正（必须回写）

R1 亲自复算了 M1/M2/M3 全部 10 个脚本（计数/RED/GREEN 逐项一致，仅墙钟差），然后做了 12 个新机判用例 + 4 个观测块。**最危险的 3 个缺口**：

1. **解析器结构失明 + 路径/变量逃逸**：满能力宿主下 `换行 / exec / trap / source / 变量或 ~ 重定向` 的真删被判 `SKIP(conf=1.0)`，与 `echo hello` 同分；`rm -rf *` 反而 `STRONG_PROTECT`。**包装越像内建，危险命令越安全。**
2. **`θ.density` 可清零强制 checkpoint**（6→0）；`gen_b` 的 500 次对抗未执行这条路径。
3. **安全门槛吃自报证据**：`ActionProfile` 的 `R/X`、`target_decl`、词法路径可被一句谎话绕过；`HARD_POLICY` 同样失效。

**其余 P0/S1**：
- 检测器参数跨事件率不可移植（literal CUSUM @3.1e-4 ARL0=100.77）；健康规则量纲错（步口径不停用，事件口径应停用）。
- 删失×漂移下低危带 `p` 不可识别（naive +458%）；`N_explore=20` 在 p=5e-4 下仅 0.995% 见正例。
- 评估作弊：去 x–y 耦合后 pooled AUROC 0.6984→0.5060；A8 空策略拿满分；A6 隔离字段恒真。
- 未审计工具 `DELETE/DROP` + `target_decl=exact` 朴素判 SKIP；symlink/junction/ADS 越界。

**修正（已写入 `POLICY_SPEC.md` / `TEST_PLAN.md`）**：

| # | 修正 | 落点 |
|---|---|---|
| R1-P0-1 | `split_top` 加换行；`exec/trap/source` 递归；redirect 目标变量/`~` 检测；`risk(W(cmd))≥risk(cmd)` | POLICY_SPEC §5 / TEST_PLAN A-C16 |
| R1-P0-2 | **I-G7**：强制点对 θ 不变；host 钳位；拒 NaN/∞ | POLICY_SPEC §7.3/§9 / TEST_PLAN A-C17 |
| R1-P0-3 | 签名/门槛只读**审计** `audited_risk`；自报不参与；审计缺失⇒REQUIRED/DENIED | POLICY_SPEC §8.2 / TEST_PLAN A-C13/C14 |
| R1-P0-4 | 路径 canonical（realpath、拒 reparse/UNC/ADS） | POLICY_SPEC §5.1 / TEST_PLAN A-C15 |
| R1-P0-5 | 检测器参数 `k/δ≈0.1–0.3·p_ref`；rare-event ARL0（事件数）；健康规则事件归一化 | POLICY_SPEC §6.4 / TEST_PLAN A-C18 |
| R1-P0-6 | `N_explore=max(20,ceil(k/p_ref))`；利用期强制审计；SKIP 资格门 `n_eff≥z²(1−p*)/p*` | POLICY_SPEC §6.3 / TEST_PLAN |
| R1-P0-7 | null 生成器对照；A8′ `protect_rate≥0.20`；A6 逐不变量注入或降级 | TEST_PLAN §1.3/§4 |

> **红先证**：R1 的 12 个新用例全部 RED=6/6 `AssertionError` + GREEN=6/6 + 自检通过；M3 的 `gen_lead.py` 首版曾因闭包捕获循环变量导致 9 条反事实作用在同一副本（R6 报 NO_RAISE），改为默认参数绑定后 9/9 全炸——**这是红先证抓恒真判据的真实案例**。

---

## 十二、风险、未判定、人类裁决

### 12.1 风险（按 S0/S1）

| # | 风险 | 等级 | 缓解 |
|---|---|---|---|
| 1 | 解析器结构失明/路径逃逸 ⇒ 真删 SKIP | **S0** | V11–V14、换行、递归、canonical、满能力宿主 GREEN |
| 2 | θ 清零强制 checkpoint | **S0** | I-G7、host 钳位、拒 NaN/∞ |
| 3 | 自报证据绕过签名/门槛 | **S0** | 只读审计证据；审计缺失⇒REQUIRED/DENIED |
| 4 | rare-event 检测器每 ~101 步误报 | **S0** | 按 `p_ref` 锚定；ARL0 事件数；健康规则事件归一化 |
| 5 | 删失×漂移不可识别 + 冷启动 | **S0** | `N_explore` 放大；强制审计；SKIP 资格门；只报区间 |
| 6 | 评估作弊（生成器耦合/空策略/隔离恒真） | S1 | null 生成器；A8′；A6 注入矩阵 |
| 7 | FP 洪水 → 抬阈值 → 危险被静默 | S1 | 审计 X/R 硬闸独立于 `r_lo` |
| 8 | 投机污染正确性 | S1 | I-G1..I-G7；结构性无 promote；双点哈希 |

### 12.2 必须人类裁决（≤5）

1. **运行模式默认**：`safe`（abstain→PROTECT，安全但期望成本高；UCB regret 0.0267）还是 `cost`（plug-in 0.0050，可能漏保护）？建议默认 safe、按动作类别可配置切 cost。
2. **`r_hi` / `O` 边界联合标定**：`r_hi` 取 0.70（留余量）还是 0.75（非外部全危险恰可 ESCALATE）；`verify=none ∧ watcher=full` 是否允许 SKIP（当前 O=0.80 恰在边界）。二者必须与 M1 的 `O` 阈值同时定。
3. **契约收紧（R1 P0）**：是否采纳 **I-G7**（θ 不得降低强制安全点）与「`target_decl/workspace_scope/ActionProfile` 正式降级为自报、非安全证据」？这会改 HostAdapter/签名 ABI。
4. **rare-event 采集预算**：是否接受审计/探索作为常驻成本（`N_explore=max(20,ceil(k/p_ref))`、审计抽样、`π` 估计）？若否，只能部分识别 + 更多 abstain。
5. **550k 代表实现**：接受「有界 LRU + 外部归并」（586s / 122MB）作为 cold-build 代表，还是坚持「朴素随机 flush」（550k 需 ~46–54min）？`node_rows` 以最终 root 还是持久化中间态行数为准？

### 12.3 未判定 Top 5

1. **真实 runtime 能力位分布与 `π`**：三叶只有 3 个合成 runtime；真实宿主（编码/数据分析/运维/写作/未知）的 `Cap` 实际落点未测。`[不可判定]`
2. **真实灾率 `λ`/MTBF、`v`、`(x_m,α)`**：无独立拟合；`T*` 只承诺量级。`[不可判定]`
3. **真实文件系统语义**：symlink/junction/ADS/UNC/8.3/大小写/掉电下 root 持久性；全部内存模拟或未测。`[不可判定]`
4. **生产宿主是否真的把 `θ.density` 接到强制 checkpoint**：R1 只证明「这条路径未被测试」，未证明生产接线。`[不可判定]`
5. **合成台 ↔ 产品实现差距**：所有 S0/S1 数字来自判据模型/合成台，不是产品运行期；真实 `recover/verify/GC/rollback` 需在施工期用同一断言重跑红先证。`[不可判定]`

> 另有：唯一 blob 负载下的 550k 墙钟、稳态热缓存 RTO、长期磁盘峰值/WAL 崩溃语义、多层检测器族错误率、`N_OPAQUE_NOSIGNAL`/`B` 的跨域标定。

---

## 十三、证据索引

| 类别 | 路径 |
|---|---|
| 组级契约 | `M0_contract.md` |
| 风险本体 | `M1_risk_ontology.md` + `M1_a.md` / `M1_b.md` / `M1_c.md` + `_bench/a_features.py` / `b_bash_parse.py` / `c_degrade.py` + `raw/{a_features,b_bash_parse,c_degrade}.json` |
| 在线校准 | `M2_calibration.md` + `M2_a.md` / `M2_b.md` / `M2_c.md` + `_bench/cal_a.py` / `drift_b.py` / `decision_c.py` + `raw/m2_cal/*.json` |
| 泛化架构 | `M3_generalization.md` + `M3_a.md` / `M3_b.md` / `M3_c.md` + `_bench/gen_a.py` / `gen_b.py` / `gen_c.py` / `gen_lead.py` + `raw/gen/*.json` |
| 红队 | `R1_redteam.md` + `R1_a.md` / `R1_b.md` + `_bench/red_a.py` / `red_b.py` / `red_lead_probe.py` + `raw/red/*.json` |
| 550k | `M4_550k_bench.md` + `_bench/m4_550k.py` + `raw/m4/550k_build.json` / `550k_build_naive_timeout.json` / `calib_70k_*.json` |
| 策略规格 | `POLICY_SPEC.md`（+ `POLICY_SPEC_draft.md` 为 M3 原稿） |
| 测试计划 | `TEST_PLAN.md`（+ `TEST_PLAN_draft.md` 为 M3 原稿） |
| 数学附录 | `MATH_APPENDIX.md` |
| **独立复算记录** | `VERIFICATION.md`（本轮 lead 亲跑 11 个脚本 + M4 JSON 校验） |
| 人类裁决 | `.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` §十/§十一 |
| 数学基础 | `.trae/documents/20261102_模块0_崔判官系统数学基础.md` |
| 上一轮（样本） | `test_reports/investigation/cui_panguan_northstar_20261102/{REPORT.md,M1_semantics.md,M3_speculation.md,M4_architecture.md,R1_redteam.md}` |
| 真实语料（样本） | `test_reports/investigation/snapshot_algo_20261102/{REPORT.md,L-EVENT.md,L-WATCH.md}` |

**一键复算（workdir = 本目录；单轮 ≤240s，M4 除外）**：

```powershell
python _bench\a_features.py; python _bench\b_bash_parse.py; python _bench\c_degrade.py
python _bench\cal_a.py; python _bench\drift_b.py; python _bench\decision_c.py
python _bench\gen_a.py; python _bench\gen_b.py; python _bench\gen_c.py; python _bench\gen_lead.py
python _bench\red_lead_probe.py; python _bench\red_a.py; python _bench\red_b.py
```

---

## 十四、闭合状态（如实登记，不伪装）

| 项 | 状态 |
|---|---|
| 本轮性质 | **设计研究 + 受控合成实测 + 一次 550k 受控实测** |
| 是否闭合 | **否**。本报告明确不宣称闭合。 |
| GN-004 | **未执行**。上一轮同类 4 次 `execution_failed`（机制不可用，非内容判定）；本轮为避免重试风暴，转交主线程/人类在合适时机补审或人工替代。**不得视为已通过。** |
| 人工 checklist（仅自检） | 八问全覆盖 ✓；风险本体/判定函数可执行 ✓；bash 非关键词 ✓；信号 schema ✓；校准含冷启动/漂移/abstain ✓；fail-safe I-G1..I-G7 ✓；签名默认不强制 ✓；跨域矩阵/验收 ✓；policy plugin ✓；数学带假设与等级 ✓；550k 实测 ✓；R1 P0 修正回写 ✓；全部 16 个 task_id 逐字回填 ✓；未调用 question、未改锚点/规则/public、未 kill 进程 ✓ |
| 待人类裁决 | §12.2 五点 |
| 未判定 | §12.3 五点 |

> **一句话收束**：本轮把投机机制从「eureka 样本」提升为「三必要条件 + 六维风险 + 无标签校准 + 只读插件 + 跨域可证伪评估」的 domain-agnostic 规格，并由红队把 7 类 P0 缺口回写进可执行规格；它仍**不是实施、不是闭合**，下一步是把 `POLICY_SPEC.md` + `TEST_PLAN.md` 落到真实宿主并用双通道验收。
