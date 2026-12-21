# W2-C · f26-Q5a 品牌清点（可感知面 vs 代码面）+ Q5b 载波/接口只读校验

> **性质**：只读清点 + 分类登记。**未改任何 cherry/opencode 文件**；未跑 live；未写 `public/` / `current-note`。写面仅本 ledger。
> **人类裁决依据**：`volume_03_alignment.md §二 f26-Q5a/Q5b`；`DECISION_ALIGNMENT.md §2.3`；`f30/spec + note §⑤ U15 / U15-H1`。旧口径「374 文件 / 2337 处」为 f30 面外大清单（含 `@cherrystudio` 包名等功能标识），**本轮不直接沿用该数字作可感知残留**，而是按「可感知 vs 代码」重新清点。
> **时间**：2026-11-08 静态只读扫描。

---

## 〇、扫描口径（可复算）

| 项 | 内容 |
|---|---|
| 范围 | `cherry-studio-v1.9/src`（renderer + main + preload）、`cherry-studio-v1.9/resources`、`electron-builder.yml`、`package.json`、根 `README.md` |
| 模式 | `cherry studio / cherrystudio / cherry ai / cherryai / cherryin / cherryhq / cherryclaw / opencode / open code`（大小写不敏感） |
| 排除 | `node_modules/.git/out/dist/build/__pycache__/coverage/.vite`、`.map` 产物 |
| 命中 | 目标面 **311 文件 / 1343 处**（代码/导入/测试/注释/文档均计） |
| 分类键 | **可感知**（UI 文案/展示值/i18n value/安装包）· **外部真名**（真实 provider/服务名）· **工程内部**（导入/目录/DB/日志/头/环境变量/测试/注释）· **工程文档** |

> 说明：1343 处里绝大多数是 `@cherrystudio/*` 包导入、`cherry-studio-v1.9/` 目录、服务类名、测试 describe、注释——**属人类预期内的旧工程结构**（人类 Q5a 原文：「本身这两者是仍然沿用大量逻辑旧结构的，这部分本身是预期内的内容」）。

---

## 一、人类可感知面·产品品牌残留（须清；逐条登记）

> 判据：会**渲染到用户界面 / 安装包 / 用户可读提示**的旧品牌字面。**provider/服务真名除外**（见 §二）。
> **状态：10 实例 / 4 类，全部未清（本轮静态无 cherry 写权）。**（另 3 条 provider 真名按 §二 保留，不计残留。）

| # | 类 | 文件:行 | 现值 | 建议替换 | owner / 令牌 |
|---|---|---|---|---|---|
| 1 | i18n | `src/renderer/src/i18n/locales/{zh-cn,en-us,zh-tw}.json:275` | `CherryClaw Agent 默认以全自动模式运行…`（3 语） | 去品牌：`该 Agent 默认以全自动模式运行…` | f30 / f26 集成叶；§4.2.1 C 组 i18n（**非 `eureka.*` → 需 token**） |
| 2 | i18n | 同上 `:3281`（3 语） | OVMS 安装路径 `%USERPROFILE%\.cherrystudio\ovms` | 路径实际值依赖 `install-ovms.js`；UI 文案与真实路径须同改（改成 `.eurekaagent\ovms` 属功能迁移） | f29 运行时 config / f30；**需 cherry token + 功能决策** |
| 3 | i18n | 同上 `:4818`（3 语） | `从 cherrycss.com 获取` / `Get from cherrycss.com` | 外部社区站点名；若定位为外部资源可保留并标注「外部站点」，否则中性化为「从社区获取」 | f30；**需 token** |
| 4 | renderer | `src/renderer/src/pages/code/index.ts:39` | `{ value: codeTools.openCode, label: 'OpenCode' }` | 用户可见下拉标签改中性（如 `内建代码工具` / `Eureka Code`）；`value` 不变（功能标识） | f26 §4.2.1 C 组（`eureka.*` 外 → 需 token） |

> **计数**：i18n 3 类 × 3 locale = 9；renderer 1 类 × 1 = 1；合计 **10 实例 / 4 类**（若把 §二 provider 真名也计入感知面则为 13，但按 f30 ⑥ 保留，不计残留）。

**结论**：**可感知产品品牌残留 ≠ 0**（10 实例）。按 Q5a「可感知面必须全面彻底清理」→ **阻塞 f26 签收**，直至逐条清理或人类显式接受登记。本轮无 cherry 写权，**只登记 + 给替换方案，未清**。

---

## 二、外部真名 / 服务名（保留，不计产品品牌残留）

> 依据 f30 U15-H1 ⑥：`provider registry 本体与真名` 保留（功能决策），不做产品品牌清理。

| 文件:行 | 值 | 判读 |
|---|---|---|
| `src/renderer/src/config/providers.ts:72/84` | `name: 'CherryAI'` / `'CherryIN'` | 真实外部 provider 名 → 保留 |
| `src/renderer/src/pages/settings/ProviderSettings/AddProviderPopup.tsx:262` | `{ label: 'CherryIN', value: 'cherryin-type' }` | 真实 provider 名 → 保留 |
| `i18n/*:3655` | `"cherryin": "CherryIN"` | provider 展示名 → 保留 |
| `src/renderer/src/services/ErrorDiagnosisService.ts:34` | `Failed to fetch CherryAI free models` | 外部服务日志（非 UI 主文案）→ 保留/日志面 best-effort |
| `resources/data/agents-*.json` | Mr. Ranedeer prompt（`open` 泛匹配） | **假阳性**，非品牌 |

---

## 三、工程内部面（best-effort；预期内，登记不阻塞）

| 面 | 代表 | 处置 |
|---|---|---|
| `@cherrystudio/*` 包导入 | 全仓 100+ 文件 | **预期内**（参考基底依赖）；best-effort 不迁 |
| 目录/工程名 | `cherry-studio-v1.9/`、`cherry-assistant/`、`resources/builtin-agents/cherry-assistant` | **预期内**；f30 ⑧ 保留兼容别名 |
| 存储/DB/日志/tracer | `new Dexie('CherryStudio')`、`trace.getTracer('CherryStudio')`、logger context、`CHERRY_STUDIO_BUN_PATH`、`~/.cherrystudio` | 功能标识；**保留**（改则迁移风险） |
| 出站 HTTP 身份头 | `X-Title: 'Cherry Studio'`、`X-App: 'CherryStudio'`、`User-Agent: 'CherryAI'` | 网络可见但非 UI；best-effort 登记，改动需外部服务兼容评估 |
| 测试/注释 | `describe('CherryAI provider')`、docstring 注释 | 非运行时可感知；保留 |
| 服务/agent 目录 | `cherryClaw/`、`cherry-assistant` skill | 旧结构预期内；保留 |

> **登记口径**：以上不逐文件展开（311 文件/1343 处为账面），按「类」登记；若人类要求逐文件清单，可另出 `--full` 附录（只读）。

---

## 四、工程文档（非产品 UI；保留）

| 文件:行 | 内容 | 判读 |
|---|---|---|
| 根 `README.md:3/52/55/60` | 「能力层透传 OpenCode 核，表现层基于 Cherry 1.9.13 定向改造」「`opencode serve`」 | **架构说明**（解释参考资产），非产品品牌宣传；保留；如人类要求可改人称表述 |

---

## 五、Q5b · 坐签前载波名/接口字面只读校验

> 目的：只读校验 f30 载波名 / f26 接口字面是否在实体中存在，识别差异；**不改**。

| 载波/接口字面 | 命中数（renderer src） | 判读 |
|---|---:|---|
| `MadokaSwitch` | 44 | 存在 |
| `EurekaToggle` | 29 | 存在 |
| `madokaCore` | 27 | 存在 |
| `useMadokaMode` | 18 | 存在 |
| `EurekaQuickStartButton` | 8 | 存在（退役垫片，spec 已登记） |
| `permissionModeTool` | 8 | 存在 |
| `AgentModal` | 18 | 存在 |
| `data-eureka-tier` | 11 | 存在（U7 tier 呈现锚点） |
| `data-madoka-switch` | 5 | 存在 |
| `data-madoka-visual` | 20 | 存在 |
| `EurekaAgentService` | 25 | 存在 |

**结论**：载波名 / 接口字面 **零差异**（全部实体存在且命名一致）；`EurekaQuickStartButton` 为登记的退役垫片，非差异。**Q5b 只读校验 = PASS（静态）**；不改实体、不构成 live 证据。

---

## 六、三段交接 / wall

- **(1) 工程过程**：定扫描口径 → 扫描 311 文件/1343 处 → 逐条分类（可感知 / 外部真名 / 工程内部 / 工程文档）→ 可感知残留逐条登记 + 替换方案 → 载波名只读校验。
- **(2) 交接状态**：**可感知残留未清（10 实例 / 4 类）**，阻塞签收；外部真名保留；工程内部登记不阻塞；Q5b 静态 PASS。**未改任何文件。**
- **(3) 最终结果**：本文件。未跑 live、未写 public/current-note、未宣称 Q5a 闭合。

---

## 七、W2-C2 处置更新（2026-11-08 · append-only）

> 完整执行记录 = `ledger/w2c2_i18n_cleanup.md`；变更档 = `.trae/documents/20261108_模块0_f26W2C2品牌i18n清理.md`。

- **可感知残留 10 实例**：**10/10 逐条核验（文件/键/当前值）**；**0/10 修改** —— 全部落在 `eureka.*` 之外（`agent.cherryClaw.warning.bypassPermissions` ×3 / `ovms.description` ×3 / `settings.display.custom.css.cherrycss` ×3 / `pages/code/index.ts:39` label ×1），**§4.2.1 C 组无写权**，不越界。
- **token 申请 T1–T4**：已出（i18n 非 `eureka.*` 三键 + `code/index.ts` 标签）；未改证据 = `code/index.ts` SHA-256 前后一致 `9d6f62da…a766`。
- **H2 旧名（另行项，非 10 残留之一）**：三语 `eureka.f25.planEntry.inject` 已改 `kongming-spec-forge` → `X4-kongming-spec-forge`（授权内）；cherry 可感知面残留 **0**。
- **provider 真名**：`CherryAI` / `CherryIN` 保留。
- **三值**：H2 = **已完成**；10 残留 = **登记完成 / 未清（阻塞签收）**。

---

## 八、W2-C3 处置更新（2026-11-08 · append-only）

> 完整执行记录 = `ledger/w2c3_brand_cleanup.md`；变更档 = `.trae/documents/20261108_模块0_f26W2C3品牌可感知清理.md`。
> 授权依据 = 人类 f26-Q5a 裁决「人类可感知面必须全面彻底清理」+ W2-C3 任务单（经 W2-C2 交接 TK-1）。

- **可感知残留 10 实例**：**10/10 清零**（T1 `agent.cherryClaw.warning.bypassPermissions` ×3 / T2 `ovms.description` ×3 / T3 `settings.display.custom.css.cherrycss` ×3 / T4 `pages/code/index.ts:39` label ×1）。
- **三语同步**：T1/T2/T3 三语值本地化一致；T4 单文件 label 改 `Built-in Code Tool`（`value: codeTools.openCode` 不变）。
- **provider 真名**：`CherryIN`（i18n）/ `CherryAI`/`CherryIN`（providers.ts）保留。
- **内部面**：`.cherrystudio` 安装路径（`install-ovms.js` 功能真实值）、`agent.cherryClaw` 键名、DB/日志/注释未改。
- **校验**：三语 `json.load` OK；值级品牌残留扫描三语全 0（`provider.cherryin` 除外）；`check-i18n.ts` RC0；`tsgo typecheck:web` 唯一错误为 f35 `soundscape/__tests__/adapters.test.ts`（其它支线，与本叶无关）。
- **三值**：10 残留 = **已清零**；**阻塞签收项解除**（本文件 §一/§七 旧「未清」为历史快照，现状见本节）。
