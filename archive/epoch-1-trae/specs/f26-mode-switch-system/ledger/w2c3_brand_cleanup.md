# W2-C3 · f26-Q5a 可感知品牌残留清理（10/10 清零 · 静态执行）

> **角色**：W2-C3（cherry 可感知品牌残留清理叶）。**只改可感知 i18n/标签**。
> **授权依据**：人类 f26-Q5a 裁决「人类可感知面必须全面彻底清理」（经 W2-C3 任务单下达）；TK-1（cherry 渲染面，由 W2-C2 交接本叶）；`cherry-write-surface.md` C/J 组（locales 文件已列名）。文件级列名早于该裁决，本次以 f26-Q5a 裁决 + W2-C3 任务单为授权载体；**不泛化**到其它 cherry 文件。
> **时间**：2026-11-08。**四锚已读**：spec.md / topology.md / tasks.md / checklist.md + note.md。
> **s0401 判定**：目标 = cherry 可感知 i18n 值 + `code/index.ts` 用户可见 label（TK-1 受控面）；**ALLOWED**（裁决授权 + 值级改动）；未触 `public/` / `.trae/rules/` / `current-note` / `DECISION_SHEET`。

---

## 〇、首屏结论

| 项 | 结论 |
|---|---|
| 可感知残留 | **10/10 清零**（4 类 × 三语/单语），逐条 before/after/哈希/证据 |
| 三语一致 | **一致**（同键同语义，locale 值本地化） |
| provider 真名 | `CherryIN`（i18n）/ `CherryAI`、`CherryIN`（providers.ts）**保留** |
| 内部面 | 路径/DB/日志/注释/键名**未改**（`agent.cherryClaw` 键名保留，非可感知） |
| 产品逻辑 | **零改动**（仅字符串值 / label 字面） |
| 校验 | 三语 `json.load` OK；`check-i18n.ts` RC0；`tsgo typecheck:web` 仅遗留 `soundscape/__tests__/adapters.test.ts`（f35 其它支线，与本叶无关），本叶文件 0 error |
| live | **未跑** |

---

## 一、T1 — `agent.cherryClaw.warning.bypassPermissions`（3 语）

| 文件 | 键 | BEFORE | AFTER |
|---|---|---|---|
| `locales/zh-cn.json:275` | `agent.cherryClaw.warning.bypassPermissions` | `CherryClaw Agent 默认以全自动模式运行。所有工具执行时不会请求批准。` | `该 Agent 默认以全自动模式运行。所有工具执行时不会请求批准。` |
| `locales/en-us.json:275` | 同上 | `CherryClaw agents run with Full Auto Mode by default. All tools execute without asking for approval.` | `This agent runs with Full Auto Mode by default. All tools execute without asking for approval.` |
| `locales/zh-tw.json:275` | 同上 | `CherryClaw Agent 預設以全自動模式執行。所有工具執行時不會請求批准。` | `該 Agent 預設以全自動模式執行。所有工具執行時不會請求批准。` |

> 键名 `cherryClaw` 属内部路径（不渲染），按「内部不强行改」保留；仅清值。

## 二、T2 — `ovms.description`（3 语；只清可感知文案，不动功能）

> **功能边界**：`resources/scripts/install-ovms.js` 实际安装到 `~/.cherrystudio/ovms`（L28/L63）。若把显示路径改成 `.eurekaagent\ovms` 会与真实安装路径不一致 ⇒ 属功能迁移（需 f29 决策）。本叶**只中性化人类可感知文案**，不动功能，也不声称错误路径。

| 文件 | 键 | BEFORE（片段） | AFTER（片段） |
|---|---|---|---|
| `locales/zh-cn.json:3281` | `ovms.description` | `<p>OVMS 安装路径: '%USERPROFILE%\.cherrystudio\ovms' .</p>` | `<p>OVMS 安装路径由安装脚本自动创建。</p>` |
| `locales/en-us.json:3281` | 同上 | `<p>OVMS Install Path: '%USERPROFILE%\.cherrystudio\ovms' .</p>` | `<p>OVMS install path is created automatically by the install script.</p>` |
| `locales/zh-tw.json:3281` | 同上 | `<p>OVMS 安裝路徑：'%USERPROFILE%\.cherrystudio\ovms' 。</p>` | `<p>OVMS 安裝路徑由安裝腳本自動建立。</p>` |

> 准确性：`fs.mkdirSync(csOvmsDir,{recursive:true})` 确实由安装脚本创建目录 ⇒ 中性表述事实成立。其余四段（下载/添加/Windows/指南）不动。

## 三、T3 — `settings.display.custom.css.cherrycss`（3 语）

| 文件 | 键 | BEFORE | AFTER |
|---|---|---|---|
| `locales/zh-cn.json:4818` | `settings.display.custom.css.cherrycss` | `从 cherrycss.com 获取` | `从社区获取` |
| `locales/en-us.json:4818` | 同上 | `Get from cherrycss.com` | `Get from the community` |
| `locales/zh-tw.json:4818` | 同上 | `從 cherrycss.com 取得` | `從社群取得` |

## 四、T4 — `pages/code/index.ts:39` 用户可见下拉 label

| 文件:行 | 键/字段 | BEFORE | AFTER |
|---|---|---|---|
| `src/renderer/src/pages/code/index.ts:39` | `CLI_TOOLS[].label`（`value: codeTools.openCode`） | `{ value: codeTools.openCode, label: 'OpenCode' }` | `{ value: codeTools.openCode, label: 'Built-in Code Tool' }` |

> **value 不变**（`codeTools.openCode`，功能标识）。选 **中性**表述而非新品牌名，避免臆造未获批品牌；若主线程裁定用 eureka 品牌，可一行切 `'Eureka Code'`（本叶不擅自造品牌）。
> 该文件未在 `cherry-write-surface.md` 静态列名；本次由 f26-Q5a 裁决 + W2-C3 任务单显式授权，**不视为对外推先例**。

---

## 五、哈希 / 证据（机判）

| 文件 | 改前 SHA-256 / bytes | 改后 SHA-256 / bytes |
|---|---|---|
| `locales/zh-cn.json` | `6232208d…e29ee8` / 232187 | `8951c82e…f693a1` / 232161 |
| `locales/en-us.json` | `175bd79d…f6328` / 242342 | `af1c75fe…c992b` / 242344 |
| `locales/zh-tw.json` | `b8597f83…9268ce` / 234640 | `535a438d…d7709b` / 234611 |
| `pages/code/index.ts` | `9d6f62da…4a766` / 8756 | `4bcbaa16…c6d2d` / 8766 |

**校验命令与结果**：

- `python json.load` 三语：**均解析成功**。
- 值级残留扫描（全 locale 字符串值，大小写不敏感）：`cherrycss` = 0 / `.cherrystudio` = 0 / `CherryClaw` = 0 / `Cherry Studio` = 0 / `CherryStudio` = 0 / `CherryAI` = 0 / `CherryIN` = 1（仅 `provider.cherryin`，**外部真名保留**）——三语同。
- `node scripts/check-i18n.ts`：**RC 0**（键结构三语一致，仅值变更）。
- `tsgo --noEmit -p tsconfig.web.json --composite false`：**RC 2**，唯一错误 `src/renderer/src/services/soundscape/__tests__/adapters.test.ts(81,39): TS2322`（f35/W4-P4 其它支线遗留，**与本叶 4 文件无关**）；本叶 4 文件 0 error。

---

## 六、保留项（不计残留）

| 位置 | 值 | 判读 |
|---|---|---|
| `locales/*` `provider.cherryin` | `CherryIN` | 真实外部 provider 名 → 保留（f30 U15-H1⑥） |
| `config/providers.ts:72/84` | `CherryAI` / `CherryIN` | 真实 provider 名 → 保留 |
| `agent.cherryClaw` 键名、`.cherrystudio` 安装路径、DB/日志/注释 | — | 工程内部面（不可感知），按任务不强行改 |
| `resources/scripts/install-ovms.js` | `~/.cherrystudio/ovms` | 功能真实路径，未改（路径迁移属 f29 决策） |

---

## 七、三段交接 / wall

- **(1) 工程过程**：读四锚 + 清点/前序 ledger → 记录改前哈希 → T1→T4 逐条值级替换（三语同步）→ `json.load` + 残留扫描 + `check-i18n` + `tsgo` → 写本 ledger + 变更档 + append f26 tasks/checklist/brand_inventory。
- **(2) 交接状态**：**可感知残留 10/10 清零**；未清 = 0；provider 真名保留；逻辑零改。**阻塞项解除**（`w2c_brand_inventory` §八 已更新）。
- **(3) 最终结果**：本文件 + 4 文件改动 + 变更档 `.trae/documents/20261108_模块0_f26W2C3品牌可感知清理.md`。**未跑 live、未写 public/current-note/DECISION_SHEET、未改 CodeToolsService.run()/claudecode/23333、未 git 提交。**
- **wall / 资源**：纯静态读改 + 文档 + 一次 `check-i18n` + 一次 `tsgo`（编译，非测试执行）；未起 dev、未占端口、未触共享核/桥。累计 ≈ 18min（未仪器化，登记为静态作业，不作产品判据）。
- **协同提示**：TK-1 为 cherry 单写窗口（M 组标注「与其它 cherry 写者不并行」）。本叶按 W2-C3 任务单使用 TK-1；若与 W4-P4 同刻，请主线程确认串行已生效（本叶只写 i18n + `code/index.ts`，与 W4-P4 文件集不重叠）。
