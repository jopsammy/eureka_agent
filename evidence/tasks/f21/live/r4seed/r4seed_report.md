# F21 R4 统一通道 B 第二棒：多开配置 seed 单向播种 端到端机械活测报告

> 执行者：F21 统一通道 B 第二 subagent ｜ 时间：2026-10-06 23:10–23:44 ｜ 证据根：`d:\eureka_agent\test_reports\f21\live\r4seed\`
> 被测：`20261006_模块0_多开配置seed迁移.md`（人类裁决方案 B）——父实例勾选（默认勾）→ `buildSeedPayload` 白名单 → 主进程 spawn 前落盘 → 新实例首启 `readConfigSeedOnce` 读后即删 → 应用（`importLlmSeed` + `localStorage['onboarding-completed']='true'`）。
> 预算：**spawn 2 次（主 1 + 授权重试 1）**，均已用；未做第三次（「不得多次反复」）。基线零重启、零配置变更、页面零 reload（我侧）；仅 UI 触发 spawn + 只读观测。

---

## 一、逐案三值结论（总表）

| # | 案 | 判定 | 主证据（文件） |
|---|---|---|---|
| C1 | 导出：勾选框默认勾 + seed 白名单精确 | **达成**（两 attempt） | `r4s_popover.png`、`r4s_seed_watch_mid.json`（`top_keys`/`llm_keys`/`providers_count=61`/`providers_with_key=1`/`models_digest16=f0ce33883e648916`）、`r4s_toast.json` |
| C2 | 落盘时序：写盘先于 spawn + 约定路径 | **达成**（两 attempt） | `excerpt_parent_seed_writes.txt`（落盘 `:22.293` → spawn `:22.305`；`:26.868` → `:26.892`）、`r4s_seed_watch_mid.json`（文件在 confirm 点击瞬间在场） |
| C3 | 读后即删（单向一次性） | **达成**（主证=新实例主进程日志；文件级观测量缺 1 项，登记） | `excerpt_inst_attempt1.txt` L14（`配置 seed 已读取并删除（单向一次性导入）` @23:17:58.155）；**对照**：attempt2 renderer 未启动→无该行、文件停留（读删行为与日志绑定，非恒真） |
| C4a | 新实例应用：providers 谱对基线等值（含 key 携带） | **达成**（间接证据链，直接 store 读数缺——见 C4b） | attempt1 主进程视角 `supported: 1→2` 翻转（`excerpt_inst_attempt1.txt` L23/L29-30）；`r4s_baseline_enabled_spectrum.json`（enabled={cherryin, **deepseek(len=35 key)**}，新鲜态=1）；seed 内容 stats 同源 |
| C4b | 新实例应用：`onboarding-completed='true'` 直接读数 | **当前不可判定**（直接读数缺；替代论证强，见 §五） | 无直接帧；归因材料：attempt1 主 UI 涌现（`excerpt_inst_attempt1.txt` L18）+ 前态对照（23:00 同 userData boot 全程无主 UI）；migrate.ts:3374「205 迁移亦写该键」机制多因登记 |
| C5 | 非迁移面：`Data/`（agents.db）未随迁 | **达成**（日志证据） | `excerpt_inst_attempt2.txt`（`Migrations table not found; assuming fresh database state` → 9 迁移全过；`data_0001: 0 messages`；fresh `sessions`） |
| C5' | 非迁移面：backup slice（webdav/s3） | **弱·登记**（基线本身未配置 → 本项无区分力） | `r4s_preflight.json`（`webdavConfigured:false`,`s3Configured:false`） |
| C6 | 受控关闭 + 零残留 | **达成**（两 attempt） | `r4s_result*.json` residue 节；收尾终扫见 §七 |
| C7 | 基线五口连坐（owner 恒定） | **达成**（每 attempt 7 采样点全 alive；跨批 4096 owner 变更=外部扰动，登记） | `r4s_result*.json` baseline 节 |
| I7 | 器械自检（基线前置） | **达成** | `r4s_preflight.json`、`r4s_baseline_final_state.json` |
| I8 | 红先证（两跑制 ≥2 条） | **达成**（3 条全 RED，两 attempt） | `r4s_result*.json` i8 节 |

**总判**：R4 seed 产品链（导出→写盘→读删→应用）**主体达成**（跨两次 spawn 的证据链拼接闭合：写盘/内容 = attempt2 直证；读删/应用 = attempt1 日志链 + 主进程视角翻转）；唯一直接读数缺口 = 新实例 renderer store（C4b）判「当前不可判定」；第三状态：**待裁决是否追加 spawn 或接受证据链替代**。

---

## 二、I7 器械自检（前置，2026-10-06 23:10–23:44）

| 项 | 值 | 证据 |
|---|---|---|
| baseline 五口 LISTEN + owner | 5173:21176 · 9333:22620 · 8770:22276 · 4096:13204→17564 · 23334:22620 | `r4s_preflight.json` ports 节（2 采样稳定）、`r4s_result*.json` baseline 节（各 7 采样） |
| `#/agents` 可达 | spawn 钮锚点命中 = 1；textarea=2 | `r4s_preflight.json` store 节 |
| timeOrigin | `1791298848873.2`（preflight / attempt1 / attempt2 三处一致 ⇒ 测试窗内我侧零 reload；**23:42:35 外部重载**见 §八-E2） | `r4s_preflight.json`、两 attempt stdout |
| 供应商前置态 | providers 61 / **带 key 1（deepseek，len=35）** / enabled={deepseek,cherryin} / 四模型=qwen(cherryai)×4 | `r4s_preflight.json`、`r4s_baseline_enabled_spectrum.json` |
| 前置判定 | **precondition OK**（基线有真实用户 provider——未触发「前置缺失」改判） | 同上 |

---

## 三、I8 红先证（反事实两跑制：RED=故意错期望→必 AssertionError；GREEN=正向）

| # | 反事实断言（RED） | 期望 | 实测（两 attempt 均） | GREEN 对照 |
|---|---|---|---|---|
| 1 | 「spawn 前 seed 文件**应在场**」（`assert os.path.isfile(seed_path)`） | AssertionError | ✅ raised（实际不存在） | confirm 后文件出现（+0.01s） |
| 2 | 「勾选框**应未勾选**」（`assert checked is False`） | AssertionError | ✅ raised（实际 `checked=True`） | 正向断言 `checked===true` 通过 |
| 3 | 「baseline 带 key provider = 0」（`assert providersWithKey==0`） | AssertionError | ✅ raised（实际=1） | 新实例视角带 key provider ≥1（C4a） |

⇒ 三条判据均具区分力（非恒真）。证据：`r4s_result_attempt1.json`/`r4s_result.json` 的 `i8` 节 + stdout。

---

## 四、真 spawn（UI 路径）与 seed 生命周期

| 项 | attempt 1（主） | attempt 2（授权重试） |
|---|---|---|
| 入口 | `[data-eureka="spawn-instance-button"]` clickable=true（elementFromPoint 命中 SVG 子元素） | 同 |
| 弹层 | `spawn-carry-seed` wrap/input 命中=1；**保持默认勾选**（未触碰）；预览谱 `dev-100：vite 5273 / cdp 9433 / api 23433 / kernel 4196；桥共享 8770` | 同 |
| confirm | trusted（playwright CDP Input）→ toast「已拉起 dev-100（**pid 21864**）」 | toast「已拉起 dev-100（**pid 15312**）」 |
| 落盘 | `配置 seed 已落盘` 23:17:22.293 → `已 spawn` 23:17:22.305（**写先于 spawn 12ms**） | 23:31:26.868 → 23:31:26.892（**24ms**） |
| seed 观测量 | 出现 @click（−0.06s 相位）；**文件 stats 缺**（监视线线程崩，器械缺陷 D1） | 出现 @click+0.01s；**stats 完整**（见下） |
| 新实例硬口 | vite+cdp 于 confirm+16s 内 LISTEN | vite+cdp 于 confirm+23s 内 LISTEN；主进程 `runtime_ports.json written {cdp: 9433}`（`excerpt_inst_attempt2.txt`） |
| 关闭 | kill_tree(21864) → 四口 1.3s 全空 | kill_tree(15312) → 四口 1.3s 全空 |

**attempt-2 seed 文件内容直证**（`r4s_seed_watch_mid.json` → `file_stats`，只落统计不落明文）：

```json
{"sha256_24":"7f14d5f3af78b76e18383c46","size":42750,
 "top_keys":["llm","onboardingCompleted","schemaVersion"],
 "llm_keys":["defaultModel","providers","quickAssistantId","quickModel","settings","topicNamingModel","translateModel"],
 "providers_count":61,"providers_with_key":1,
 "models_digest16":"f0ce33883e648916","onboardingCompleted":true}
```

- 顶层键集与 llm 键集 = 白名单**精确等值**（7 字段，backup/主题等零出现）；
- `providers_count=61` = 基线全量；`providers_with_key=1` = 基线 1 个 key（deepseek）；
- `models_digest16` 与 preflight 基线四模型摘要**逐位一致** ⇒ seed 携带了基线的模型选择。

---

## 五、新实例侧取证（C4）——直接读数缺口与替代证据链

**直接读数（两者均未取得，判「当前不可判定」）**：
- attempt 1：CDP 已连（+4m18s），eval 循环 120s 未通过我侧就绪条件 → **器械缺陷 D2**（就绪条件要求 truthy `location.hash`；HashRouter 空 hash 为合法态）+ D3（逐次返回未落诊断，无法完全区分失败病因）；
- attempt 2：连接（+25s）后发现 `window.store === undefined` 持续 150s（`r4s_result.json` → `new_eval_diag`，逐次 `__err__: TypeError ... getState`）——**renderer 未完成启动**：冷 `.vite-offset-100` + **并行分支实时编辑 src**（`BlockManager.ts` mtime 23:32:15；vite `page reload` 循环 23:32:07→23:32:59+，见 `excerpt_hmr_reloads_attempt2.txt`）⇒ **环境被并行分支扰动**，按纪律判「当前不可判定」不硬凑。

**替代证据链（跨两次拼合）**：

1. **读删直证**：attempt1 新实例主进程 `配置 seed 已读取并删除（单向一次性导入）` @23:17:58.155（该行仅 `imported` 分支打印=解析成功）；对照 attempt2 未读→文件停留 ⇒ 非恒真。
2. **providers 应用直证（主进程视角）**：attempt1 同一实例 `ApiServerUtils`（其读 = `executeJavaScript(window.store.getState())` **实时读 renderer store**）：
   - 23:18:00.341 `supported: 1, total: 61`（新鲜态：仅 cherryin enabled）
   - 23:18:15.357 `supported: 2, total: 61`（**= 基线 enabled 集 {cherryin + deepseek}**）
   - deepseek（enabled+带 key）在新鲜态不存在、无人类操作 ⇒ 唯一来源 = seed 的 `importLlmSeed` 合并 ⇒ **dispatch 已应用**。（apply 时延 ∈ (2.2s, 17.2s)，受 rehydrate + 动态 import 影响，登记。）
3. **onboarding 旗（entailment + 机制多因登记）**：`applySeedToStore` 内 `dispatch` 与 `localStorage.setItem` 相邻同步（其间无 await），种子 `onboardingCompleted:true` 已直证 ⇒ 置位语句必已执行；但 attempt1 主 UI 涌现（+36.1s）**早于**可证的 dispatch 时窗，且 `store/migrate.ts:3374` 的 persist **205 迁移亦写同一键** —— 主 UI「因何而开」存在机制多因，直接读数缺位 ⇒ 该子项坚持判「当前不可判定」，不并档为达成。
4. 前态对照：同一 userData 的 23:00 boot 全程（≥4.5min）无主 UI、0 quickStart 行（与 14:44/23:17 两 boot 的第 24 行分布对照）⇒ 出发点非「残留已置位」。

**结论口径**：C4a（providers/模型等值）达成（强）；C4b（onboarding 旗直接读数）当前不可判定（替代论证强、机制多因、直接帧缺）。

---

## 六、非迁移面（C5）

- **agents.db**：attempt2 日志直证新实例 DB 为**全新建库**——`Migrations table not found; assuming fresh database state` → 9 迁移全过（v0→v8）→ 8 数据迁移（`data_0001: totalMessages: 0` → 无继承消息）→ `Database initialized successfully`；路径 = `<实例根>/userData/Data/agents.db`（per-instance）。⇒ 父 `%APPDATA%\CherryStudioDev\Data\agents.db`（1183 sessions，`r4s_preflight.json`）**未随迁**。
- **backup slice**：种子顶层键与 llm 键集白名单已结构性排除 backup；但基线 webdav/s3 均未配置 ⇒ 本项**无区分力**，登记待有配置环境时补验。

---

## 七、受控关闭 + 零残留 + 基线连坐

- 关闭：仅 `taskkill /PID <toast pid> /T /F`（21864 / 15312），四口 1.3s 全空；无定向补杀触发。
- 零残留（两 attempt + 终扫 23:43:25）：`5273/9433/23433/4196` free；`dev-100` 实例根、`eureka_config_seed.json`、`runtime_ports_dev-100.json`、`out-offset-100`、`.vite-offset-100` 全不存在；`dev-100` 相关进程谱为空；spawn pid 已死。
- 基线连坐：**14 个采样点**（attempt1 ×7 + attempt2 ×7）五口全 alive 且 owner 集合恒定（21176/22620/22276/17564/22620）；基线页面终态 `#/agents`、popover 无残留（`r4s_baseline_final_state.json`）。
- 边界声明：未重启/清场/杀基线、未动 23333、未改任何产品代码与配置、未碰 `public/**`；全部写入仅在 `test_reports/f21/live/r4seed/`。

---

## 八、器械/环境异常登记（5 项）

| # | 类型 | 内容 | 后果 |
|---|---|---|---|
| D1 | 器械缺陷 | `SeedWatcher` 用 `time.strftime('%H:%M:%S.%f')`（`%f` 非法）→ attempt1 线程在首现时崩，`file_stats`/消失观测丢失 | attempt1 seed stats 缺（由 attempt2 补齐） |
| D2 | 器械缺陷 | store 就绪条件要求 truthy `hash`——HashRouter 空 hash 合法态被误拒 | attempt1 直接读数未取得（已修：attempt2 去 hash 条件） |
| D3 | 器械缺陷 | 逐次 eval 诊断未落痕（attempt1） | attempt1 失败病因仅能推断，如实登记 |
| E1 | 环境扰动 | 并行分支实时编辑 src（`BlockManager.ts` 等，23:32–23:36+）→ 新实例 vite `page reload` 循环 + 冷缓存 → renderer 未完成启动 | attempt2 直接读数判「当前不可判定」；登记备用检测帧（`excerpt_hmr_reloads_attempt2.txt`） |
| E2 | 环境扰动 | 基线 4096 owner 13204→17564（preflight→attempt1 间，外部重启核）；23:42:35 基线页面被外部 reload（timeOrigin 变更；我最后一次交互 30s 前且零 reload） | 连坐采样按各 attempt 内恒定判；跨批差异登记为外部 |
| E3 | 疑点登记 | attempt2 在 cdp 端口刚 UP（+25s）即 prewarm/连接（唤醒空 target）——对 renderer 冷启动的干扰不可排除 | 建议未来活测延后连接至 `里程碑：渲染层可交互` 日志行出现 |

---

## 九、待裁决项

1. **C4b 处置**：接受「日志链 + entailment」替代判据（判达成），或追加**第三次 spawn**（需人类豁免「不得多次反复」预算；建议窗口：并行分支停编 src + `.vite-offset-100` 预热 + 连接延后至 module-top 行）。
2. **onboarding 门机制归因**：主 UI 早于可证 dispatch 时窗 + 205 迁移亦写同键 ⇒ 是否需要在 R4 spec/变更档补登「首启主 UI 开门机制多因」备注。
3. **C5' backup 抽验**：是否在有 webdav/s3 配置的环境补一例（当前无区分力）。

---

## 十、复算命令

```powershell
# seed 文件内容统计（attempt2 直证）
python -c "import json;d=json.load(open(r'd:\eureka_agent\test_reports\f21\live\r4seed\r4s_seed_watch_mid.json',encoding='utf-8'));print(d['file_stats'])"
# 新鲜态 vs 基线 enabled 谱（supported 1→2 归因）
python D:\eureka_agent\test_reports\f21\live\r4seed\r4s_analysis_providers.py
# 读删 / 应用翻转 日志行
Select-String -Path "d:\eureka_agent\test_reports\start_dev_dev-100.log" -Pattern "配置 seed 已读取并删除|Providers filtered|module-top|quickStart" | Select-Object -First 40
# 父实例落盘先于 spawn
Select-String -Path "d:\eureka_agent\test_reports\start_dev_latest.log" -Pattern "配置 seed 已落盘|多开实例已 spawn" | Select-Object -Last 8
# 基线 enabled/key 谱（记录值= r4s_baseline_enabled_spectrum.json；基线此后已被外部 reload，重跑值可能漂移）
python D:\eureka_agent\test_reports\f21\live\r4seed\r4s_baseline_spectrum.py
```

## 十一、证据文件索引（本目录）

`r4s_preflight.json` · `r4s_recon.json` · `r4s_result_attempt1.json` + `r4s_k5_stdout_attempt1.txt` · `r4s_result.json` + `r4s_k5_stdout_attempt2.txt` · `r4s_seed_watch_mid.json`（seed 内容 stats）· `r4s_toast.json` · `r4s_spawn_poll.json` · `r4s_baseline_enabled_spectrum.json` · `r4s_baseline_final_state.json` · `r4s_popover.png` · `excerpt_inst_attempt1.txt` · `excerpt_inst_attempt2.txt` · `excerpt_hmr_reloads_attempt2.txt` · `excerpt_parent_seed_writes.txt` · 脚本：`r4s_lib.py` / `r4s_k5.py` / `r4s_preflight.py` / `r4s_analysis_providers.py` / `r4s_archive_excerpts.py` / `r4s_baseline_spectrum.py` / `r4s_baseline_final.py`

> 附注：`dev-100` 实例根为**既有残留**（前轮多轮活测留下，2228 文件；recon 登记），按同族清场惯例（b2final2）在两 attempt 收尾整体移除——无任何我侧新增残留；`start_dev_dev-100.log`（日志汇聚件）按惯例保留为证据源。
