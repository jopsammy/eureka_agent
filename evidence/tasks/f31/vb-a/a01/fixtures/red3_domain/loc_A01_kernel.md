# f31 · A-01 核侧落位审计（loc_A01_kernel.md）

> **锚位**：f31 支线（架构审计与清理）Route A 工作包 **A-01「核侧落位审计」** 的交付件（ledger 分册）；第二落点 = `.trae/specs/f31-architecture-audit/ledger/`。
> **依据**：`topology.md §三` A-01 行独立闭合判据；`tasks.md §3.1` VB-A 行；`checklist.md §二` A-01 行；A-00 基准 = 同目录 `loc_audit_base.md`（域1 节 + §二 口径）+ `baseline_snapshot_T0.md`（§三-1）；落位基准 = `.trae/specs/工程目录拓扑.md` §六 行1（只读对账，I4）。
> **审计期纪律**：只读对账、不改现状（I1/I3；对 `opencode/**` 零写入，git 仅 `status/diff/log` 只读命令）；A 路只登记不定性（裁定归 C-01）；判定必挂依据行 + 实体证据（I6）；证据不足 → 当前不可判定；不判"有无用"（B 路镜头）。
> **撰写时间**：2026-10-17；执行者：f31·B1·A-01 委派 subagent（只读核侧；写面 = 本文件 + `test_reports/f31/vb-a/a01/**`）。
> **证据总目录**：`test_reports/f31/vb-a/a01/`（枚举 / git 回执 / 扫描输出 / 哈希与 mtime / 红先证两跑）。

---

## 一、审计范围、口径与基准复核

### 1.1 范围与对账单位

- **范围**：域1 · 核侧 `opencode/**`（只读）。顶层层级 1 全枚举 + `packages/` 层级 1 全枚举；不深入 `node_modules`/`.git`/构建产物内部（A-00 §一 特例规则）。
- **对账单位（A-00 域1 原文）**：顶层对象逐一 + `packages/` 逐子项 + 两授权文件改动状态核对（是否仅此两文件有改动痕迹）+ 隔离约束核验（`modules/` 无引用核源码证据）。
- **计数基准（修正后，见 1.2）**：顶层 = **64**；`packages/` 子项 = **32**（T0 文字计数 30 为笔误，实测与 T0 全列表均为 32）。
- **应然要点（基准）**：基线零改动 + 唯一授权例外 = `packages/core/src/tool/edit.ts` 与 `write.ts` 的 `CorrectedError.feedback` 透传（2026-08-08 人类裁决）；不进 `modules/`；只能由 U0 经 `opencode serve` HTTP API 引用；源码锚点 `opencode/packages/protocol/src/groups/`（拓扑 §六 行1 / AGENTS §4.2/§4.4）。

### 1.2 计数基准修正（F-01）

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| F-01 | `packages/` 子项计数基准（A-00/T0 文字「30」） | A-00 `loc_audit_base.md` 域1 节 / `baseline_snapshot_T0.md` §三-1（文字计数 30） | T0 快照自身全列表实列 32 名；本次实测 = 32 名（两方 32 名逐一对应、同一名称集） | 偏差（基准件文字计数与其实测/自列表不符；口径修正项，非对象集漂移） | `packages_tree.txt`（DIRS=32）+ python `os.listdir`（PKG_COUNT=32，2026-10-17）；T0 名单与实测名单逐名一致（见 §三 P-01..P-32） | 无新增/缺失对象；供 C-01 汇总与 A-00 口径同步；本分册与断言口径按 32 执行（委派 brief 修正条款） |

### 1.3 基准指纹复核（I4 防私改）

- 复算：`python hashlib` SHA256（2026-10-17）= `298B7B5B11132726B2096FFA07BA95584E27A6C84FD4DBA9D8C10E6377B9171C`，与 A-00 §3.1 冻结值**逐字一致** → **未触发重开条件**（topology §十三 行1）。
- 证据：`test_reports/f31/vb-a/a01/base_hash.txt`。

---

## 二、顶层对象逐一判定（64 项）

> 枚举：`f31_tools.py tree --path opencode --depth 1`（FILES=46 + DIRS=18 = 64 项）；证据 = `opencode_top_tree.txt`。全 64 项在位、名称与 T0 名单一致；除 `dist_backup_20260925`（K-45，偏差）与 `bun.lock`（K-43，工作区差异转 §四 T-10）外，均无差异面。`/` 结尾者为目录（括号 = 一级条目数）。

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| K-01 | `.dockerignore` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（128 B） | 合规 | opencode_top_tree.txt | — |
| K-02 | `.editorconfig` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（145 B） | 合规 | opencode_top_tree.txt | — |
| K-03 | `.git/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（11 entries） | 合规 | opencode_top_tree.txt | 只读使用（git status/diff/log） |
| K-04 | `.gitattributes` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（125 B） | 合规 | opencode_top_tree.txt | — |
| K-05 | `.github/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（7 entries） | 合规 | opencode_top_tree.txt | — |
| K-06 | `.gitignore` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（346 B） | 合规 | opencode_top_tree.txt | — |
| K-07 | `.gitleaksignore` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（511 B） | 合规 | opencode_top_tree.txt | — |
| K-08 | `.husky/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（2 entries） | 合规 | opencode_top_tree.txt | — |
| K-09 | `.opencode/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（14 entries） | 合规 | opencode_top_tree.txt | 核仓自身配置目录（与工程根 `.opencode/` 区分） |
| K-10 | `.oxlintrc.json` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（2119 B） | 合规 | opencode_top_tree.txt | — |
| K-11 | `.prettierignore` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（119 B） | 合规 | opencode_top_tree.txt | — |
| K-12 | `.vscode/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（2 entries） | 合规 | opencode_top_tree.txt | — |
| K-13 | `.zed/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（1 entries） | 合规 | opencode_top_tree.txt | — |
| K-14 | `AGENTS.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（8909 B） | 合规 | opencode_top_tree.txt | — |
| K-15 | `CONTEXT.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（32319 B） | 合规 | opencode_top_tree.txt | — |
| K-16 | `CONTRIBUTING.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（11984 B） | 合规 | opencode_top_tree.txt | — |
| K-17 | `LICENSE` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（1086 B） | 合规 | opencode_top_tree.txt | — |
| K-18 | `README.ar.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（6201 B） | 合规 | opencode_top_tree.txt | — |
| K-19 | `README.bn.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（8212 B） | 合规 | opencode_top_tree.txt | — |
| K-20 | `README.br.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（5755 B） | 合规 | opencode_top_tree.txt | — |
| K-21 | `README.bs.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（5590 B） | 合规 | opencode_top_tree.txt | — |
| K-22 | `README.da.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（5524 B） | 合规 | opencode_top_tree.txt | — |
| K-23 | `README.de.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（5721 B） | 合规 | opencode_top_tree.txt | — |
| K-24 | `README.es.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（5764 B） | 合规 | opencode_top_tree.txt | — |
| K-25 | `README.fr.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（5846 B） | 合规 | opencode_top_tree.txt | — |
| K-26 | `README.gr.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（7567 B） | 合规 | opencode_top_tree.txt | — |
| K-27 | `README.it.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（5818 B） | 合规 | opencode_top_tree.txt | — |
| K-28 | `README.ja.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（6083 B） | 合规 | opencode_top_tree.txt | — |
| K-29 | `README.ko.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（5799 B） | 合规 | opencode_top_tree.txt | — |
| K-30 | `README.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（5531 B） | 合规 | opencode_top_tree.txt | — |
| K-31 | `README.no.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（5484 B） | 合规 | opencode_top_tree.txt | — |
| K-32 | `README.pl.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（5700 B） | 合规 | opencode_top_tree.txt | — |
| K-33 | `README.ru.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（6811 B） | 合规 | opencode_top_tree.txt | — |
| K-34 | `README.th.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（7948 B） | 合规 | opencode_top_tree.txt | — |
| K-35 | `README.tr.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（5957 B） | 合规 | opencode_top_tree.txt | — |
| K-36 | `README.uk.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（7154 B） | 合规 | opencode_top_tree.txt | — |
| K-37 | `README.vi.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（6241 B） | 合规 | opencode_top_tree.txt | — |
| K-38 | `README.zh.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（5421 B） | 合规 | opencode_top_tree.txt | — |
| K-39 | `README.zht.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（5717 B） | 合规 | opencode_top_tree.txt | — |
| K-40 | `SECURITY.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（2708 B） | 合规 | opencode_top_tree.txt | — |
| K-41 | `STATS.md` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（18510 B） | 合规 | opencode_top_tree.txt | — |
| K-42 | `artifacts/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（1 entries） | 合规 | opencode_top_tree.txt | — |
| K-43 | `bun.lock` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（1103070 B）；git 状态 M（工作区 vs HEAD 差异 = 镜像 URL 字段插入，见 §四 T-10） | 合规（文件在位；差异面另判 T-10） | opencode_top_tree.txt；git_status.txt | 差异性质 = 非语义（URL-only）；T-10 判偏差并登记 |
| K-44 | `bunfig.toml` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（1032 B） | 合规 | opencode_top_tree.txt | — |
| K-45 | `dist_backup_20260925/` | 拓扑 §六 行1（基线零改动）/ AGENTS §4.2 | 未在核仓基线内的备份产物目录（git 未跟踪）；现仅存 `edit.ts.debugstub.bak`（26937 B）——D8 档所记旧核 exe 已不在 | 偏差 | `git_status.txt`（`?? dist_backup_20260925/`）+ 目录枚举（1 文件） | D8 部署批回滚资产（`20260924` 变更档在案）；保留/清理排期归 C-02；stub 本体另判见 §四 T-12 |
| K-46 | `flake.lock` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（596 B） | 合规 | opencode_top_tree.txt | — |
| K-47 | `flake.nix` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（1906 B） | 合规 | opencode_top_tree.txt | — |
| K-48 | `github/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（9 entries） | 合规 | opencode_top_tree.txt | 与 `.github/` 并存的核仓上游自带目录 |
| K-49 | `infra/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（8 entries） | 合规 | opencode_top_tree.txt | — |
| K-50 | `install` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（14150 B） | 合规 | opencode_top_tree.txt | — |
| K-51 | `nix/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（5 entries） | 合规 | opencode_top_tree.txt | — |
| K-52 | `node_modules/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（19 entries） | 合规 | opencode_top_tree.txt | 基建；登记存在性（A-00 §一 特例规则2） |
| K-53 | `package.json` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（5856 B） | 合规 | opencode_top_tree.txt | — |
| K-54 | `packages/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（32 entries） | 合规 | opencode_top_tree.txt | 子项逐一见 §三；内部改动痕迹见 §四 |
| K-55 | `patches/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（16 entries） | 合规 | opencode_top_tree.txt | — |
| K-56 | `perf/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（1 entries） | 合规 | opencode_top_tree.txt | — |
| K-57 | `screenshot-uk.png` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（83462 B） | 合规 | opencode_top_tree.txt | — |
| K-58 | `script/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（17 entries） | 合规 | opencode_top_tree.txt | — |
| K-59 | `sdks/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（1 entries） | 合规 | opencode_top_tree.txt | — |
| K-60 | `specs/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；目录（4 entries） | 合规 | opencode_top_tree.txt | — |
| K-61 | `sst-env.d.ts` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（7374 B） | 合规 | opencode_top_tree.txt | — |
| K-62 | `sst.config.ts` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（1614 B） | 合规 | opencode_top_tree.txt | — |
| K-63 | `tsconfig.json` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（131 B） | 合规 | opencode_top_tree.txt | — |
| K-64 | `turbo.json` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；文件（790 B） | 合规 | opencode_top_tree.txt | — |

**小结**：64/64 逐条有判定；合规 62 项、偏差 1 项（K-45）、差异面转 §四 1 项（K-43 → T-10）。

---

## 三、`packages/` 子项逐一判定（32 项）

> 枚举：python `os.listdir` + `f31_tools.py tree`（DIRS=32）；证据 = `packages_tree.txt`。T0 文字计数修正见 §一-1.2（F-01）。

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| P-01 | `app/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（21 entries） | 合规 | packages_tree.txt | — |
| P-02 | `cli/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（8 entries） | 合规 | packages_tree.txt | — |
| P-03 | `client/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（8 entries） | 合规 | packages_tree.txt | — |
| P-04 | `codemode/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（9 entries） | 合规 | packages_tree.txt | — |
| P-05 | `console/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（6 entries） | 合规 | packages_tree.txt | — |
| P-06 | `containers/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（8 entries） | 合规 | packages_tree.txt | — |
| P-07 | `core/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（10 entries） | 合规 | packages_tree.txt | 含 S1 授权两文件 + R18 授权四文件改动痕迹（§四 T-01/02/06/07/08/09） |
| P-08 | `desktop/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（14 entries） | 合规 | packages_tree.txt | — |
| P-09 | `docs/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（14 entries） | 合规 | packages_tree.txt | — |
| P-10 | `effect-drizzle-sqlite/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（8 entries） | 合规 | packages_tree.txt | — |
| P-11 | `effect-sqlite-node/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（5 entries） | 合规 | packages_tree.txt | — |
| P-12 | `enterprise/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（12 entries） | 合规 | packages_tree.txt | — |
| P-13 | `function/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（5 entries） | 合规 | packages_tree.txt | — |
| P-14 | `http-recorder/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（9 entries） | 合规 | packages_tree.txt | — |
| P-15 | `httpapi-codegen/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（7 entries） | 合规 | packages_tree.txt | — |
| P-16 | `identity/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（6 entries） | 合规 | packages_tree.txt | — |
| P-17 | `llm/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（11 entries） | 合规 | packages_tree.txt | — |
| P-18 | `opencode/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（18 entries） | 合规 | packages_tree.txt | 含 D8 授权三文件 + 调试桩残留（违例，§四 T-12） |
| P-19 | `plugin/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（7 entries） | 合规 | packages_tree.txt | — |
| P-20 | `protocol/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（6 entries） | 合规 | packages_tree.txt | 源码锚点目录（`src/groups/`，AGENTS §4.2） |
| P-21 | `schema/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（7 entries） | 合规 | packages_tree.txt | — |
| P-22 | `script/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（5 entries） | 合规 | packages_tree.txt | — |
| P-23 | `sdk/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（3 entries） | 合规 | packages_tree.txt | — |
| P-24 | `sdk-next/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（7 entries） | 合规 | packages_tree.txt | — |
| P-25 | `server/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（5 entries） | 合规 | packages_tree.txt | — |
| P-26 | `session-ui/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（5 entries） | 合规 | packages_tree.txt | — |
| P-27 | `slack/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（8 entries） | 合规 | packages_tree.txt | — |
| P-28 | `stats/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（5 entries） | 合规 | packages_tree.txt | — |
| P-29 | `storybook/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（7 entries） | 合规 | packages_tree.txt | — |
| P-30 | `tui/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（7 entries） | 合规 | packages_tree.txt | — |
| P-31 | `ui/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（10 entries） | 合规 | packages_tree.txt | — |
| P-32 | `web/` | 拓扑 §六 行1 / AGENTS §4.2 | 在位；子目录（10 entries） | 合规 | packages_tree.txt | — |

**小结**：32/32 逐条有判定（与 T0 全列表逐一对应）；全部合规；对象集零漂移。

---

## 四、授权两文件核对与改动痕迹全景（13 项）

> **对账口径**：两授权文件改动状态核对——**是否仅此两文件有改动痕迹**。**实测结论：否。** 工作区状态面共 13 项（11 modified + 2 untracked）；其中内容差异 10 项（含 `bun.lock` URL-only）、状态面差异 1 项（`packages/opencode/package.json`，无内容差异）、未跟踪 2 项（R18 新增测试 + D8 批备份目录）。逐条归因如下（git 只读命令取证）。
> **检出限制（如实登记）**：git 状态面覆盖 tracked 修改 + 未忽略的 untracked；**ignored 构建产物路径**（如 `packages/opencode/dist/`，其下 `opencode-windows-x64/bin/opencode.exe` 在位）不在 git 追溯面——已知的重建操作有 D8/R18 变更档在案，其余不可经 git 复核。
> **归因摘要**：S1 授权 ×2 / D8 授权 ×3 / R18 授权 ×4（授权在案，判合规）；`bun.lock` URL-only（镜像副作用，无授权来源、亦无语义面，判偏差）；`package.json` 无内容差异（判合规）；调试桩残留 ×1（无授权来源，判违例）；D8 批备份目录 ×1（判偏差）。

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| T-01 | `packages/core/src/tool/edit.ts` | AGENTS §4.2（S1 定向修复，2026-08-08 人类裁决） | 改动 = `CorrectedError.feedback` 透传分支（diff 4 行面；文件 9987 B） | 合规（授权例外） | `git_diff_stat.txt`（两文件 diff 逐字）；`file_hash_and_fix_evidence.txt`（`:117-118` 透传行；SHA256=70769534F72A80813199CD6F1556052F763BF6F8813147DB16D7DFFB07DDC49B） | diff 内容与授权描述逐字匹配（A3 deny 理由反馈路径） |
| T-02 | `packages/core/src/tool/write.ts` | AGENTS §4.2（S1 定向修复，2026-08-08 人类裁决） | 改动 = 同款透传分支（diff 8 行面；文件 4507 B） | 合规（授权例外） | `git_diff_stat.txt`；`file_hash_and_fix_evidence.txt`（`:90-91` 透传行；SHA256=953A0D7B170371B8D0FC6464438A15802B46B1EC0ADFD5848259D3782AD90129） | 同 T-01 |
| T-03 | `packages/opencode/src/agent/subagent-permissions.ts` | AGENTS §4.2 后续内核改动条款 + 人类裁决 D8（2026-09-24） | todowrite deny 注入移除（9 行面；mtime 2026-09-25 00:46） | 合规（授权例外） | `20260924_模块0_子代理待办放开与会话隔离.md`（裁决原文 + 改后 SHA256=7B1781C5780BB664C436ECABDF88A2D49C4D78782A3DC92F87AB4890F1E798C2）；现存 SHA256 与该值**逐字一致**（`file_hash_and_fix_evidence.txt`） | 未被再改动；D8 红绿/活测/回归证据在档（f13/T75） |
| T-04 | `packages/opencode/src/tool/task.ts` | 同上（D8） | childToolDenies 摘除 todowrite 注入（5 行面；mtime 2026-09-25 00:45） | 合规（授权例外） | `20260924` 变更档（改后 SHA256=D857BCD4557C3B39F413C88C09A8605AF338AD4F95F8183864CFE5E77462FFED）；现存逐字一致 | 同 T-03 |
| T-05 | `packages/opencode/test/tool/task.test.ts` | 同上（D8） | 断言预期反转（10 行面；mtime 2026-09-25 00:48） | 合规（授权例外） | `20260924` 变更档（改后 SHA256=D234756DD0CFBBEEF2E43323B719A031C08811756F1D92DA04271819AD35370E）；现存逐字一致 | 同 T-03 |
| T-06 | `packages/core/src/ripgrep.ts` | AGENTS §4.2 后续内核改动条款 + 人类批准 R18（2026-10-12） | P0 脏记录容错 + `maxFileSize`（118 行面；mtime 2026-10-12 02:39） | 合规（授权例外） | `20261012_模块0_R18核grep解析容错与参数化.md`（related_files 明列 + s0401 ALLOWED 判定；红先证/消融/隔离核证据在档 f21/r18） | — |
| T-07 | `packages/core/src/tool/grep.ts` | 同上（R18） | P1 默认 limit/max-filesize（20 行面；mtime 02:53） | 合规（授权例外） | 同 T-06 变更档 | — |
| T-08 | `packages/core/test/ripgrep.test.ts` | 同上（R18） | 回归资产 +5 例（141 行面；mtime 02:51） | 合规（授权例外） | 同 T-06 变更档 | — |
| T-09 | `packages/core/test/tool-grep.test.ts` | 同上（R18） | 新增测试文件（3968 B；未跟踪 `??`） | 合规（授权例外） | 同 T-06 变更档（related_files 明列）；`git_status.txt` | 纯新增测试资产 |
| T-10 | `bun.lock` | 拓扑 §六 行1（基线零改动） | 工作区 vs HEAD = 3181/3181 行差异，**全部为镜像 URL 字段插入**（`""` → `https://registry.npmmirror.com/...tgz`）；归一后逐行相等（非语义差异）；mtime 2026-08-07 22:31（仓导入日） | 偏差（低位，非语义） | `bunlock_diff_classify.txt`（HUNKS_TOTAL=3181 / HUNKS_URL_ONLY=3181 / HUNKS_OTHER=0）；`git_diff_stat.txt`；`file_mtimes.txt` | 无版本/依赖语义变化；来源 = 镜像下 bun install 副作用；无授权来源可引；保留/复原排期归 C-02（不自行处置） |
| T-11 | `packages/opencode/package.json` | 拓扑 §六 行1（基线零改动） | git 状态 M，但**内容差异 = 0**（默认与 `--ignore-cr-at-eol` 两个 diff 口径均无记录；numstat 空）；mtime 2026-08-07 22:31 | 合规（无内容差异） | `git_diff_stat.txt`（numstat 无本文件行）；`git status` 面 M 系行尾符/stat 缓存噪声 | 如要求状态面清零可归 C-02 可选排期（如 `git checkout --` 复原） |
| T-12 | `packages/opencode/src/tool/edit.ts` | AGENTS §4.2「后续任何内核改动须经人类裁决并留痕」/ 拓扑 §六 行1 | 含 2 处调试插桩残留（`:102-103` 与 `:163-164`，`#region debug-point B` + `void fetch("http://127.0.0.1:7777/event"...)`）；mtime 2026-08-16；不属 S1/D8/R18 任何在案授权 | 违例 | `file_hash_and_fix_evidence.txt`（逐行取证；SHA256=968E1EB9DA72791CF5DF7D9817355352EC14F6743C41FBBB743586BEDADC9FA9）；`git_diff_stat.txt`（+36 行）；F20 GN-004 复核「未见对应授权留痕」（`gn004_cp_f20_2.md` O-CP2-4 / `gn004_b6_code.md` O-2）；`20260902_模块0_B7插桩移除与四套件对账.md` 超清单登记 | 先于本审计已多处登记（2026-09-02 B7 / 2026-10-05 F20）；处置（清理或补授权留痕）不自行执行（I9；执行期 G-f31-1）；最终定性复核归 C-01/人类 |
| T-13 | `dist_backup_20260925/` | 拓扑 §六 行1（基线零改动）/ AGENTS §4.2 | 未跟踪备份目录；现仅存 `edit.ts.debugstub.bak`（26937 B）；D8 档所记旧核 exe 已不在 | 偏差 | `git_status.txt`（`??`）；目录枚举（1 文件） | D8 部署批回滚资产（`20260924` 变更档在案）；保留/清理排期归 C-02 |

**小结**：13/13 逐条有判定与归因；内容改动 10 文件中 9 文件带授权来源（S1×2 + D8×3 + R18×4），1 文件（stub）无授权来源（违例）；另 2 项为状态面（无内容差异）/未跟踪残留登记。

---

## 五、隔离约束核验（`modules/**` 引用核证据扫描）

> **预期**：核文件只经 U0 边界引用、不进 `modules/`。**扫描方法（E12 单点工具）**：① 字面 `opencode`（152 命中 / 25 文件）；② 忽略大小写 `(?i)opencode`（176 命中 / 27 文件，超集）；③ 核源码路径引 `packages/(core|opencode)`（3 命中 / 1 文件）；④ 核特征文件名（`ripgrep/subagent-permissions/wildcard/task`×`.ts`）glob（0 命中）。证据 = `scan_modules_opencode.txt` / `scan_modules_opencode_ci.txt` / `scan_modules_kernel_pathrefs.txt` + glob 回执。
> **结论**：**引用核源码证据 = 0**（无源文件导入、无核源文件副本、路径引用仅 U0 注释 3 处）；**核文件零进入 `modules/`**。词面命中 27 文件均为「配置面 / 文档面 / 测试面 / 授权探针」引用，逐条分类如下。

| ID | 文件 | 基准依据 | 实际观测（形态/命中） | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| S-01 | `modules/模块0_核适配层/u0_kernel_adapter.py` | 拓扑 §二 U0 行（唯一允许碰核的 Unit）+ AGENTS §4.4 | 15 命中：HTTP 端点/事件形状 docstring + 核源码锚点注释（含 `packages/opencode/...:10/42/1037` 3 处路径注释） | 合规 | scan_modules_opencode_ci.txt；scan_modules_kernel_pathrefs.txt | U0 边界引用（HTTP API 面）；注释级路径引不构成源码导入 |
| S-02 | `modules/模块0_核适配层/u0_http_bridge.py` | 同 S-01 | 7 命中：桥接端点映射 docstring（`与 opencode serve 同构`） | 合规 | scan_modules_opencode_ci.txt | — |
| S-03 | `modules/模块0_核适配层/sse_mapper.py` | 同 S-01 | 5 命中：SSE 事件帧消费 docstring（源码锚点注释） | 合规 | scan_modules_opencode_ci.txt | — |
| S-04 | `modules/模块0_核适配层/u0_governance_consumer.py` | 同 S-01 | 3 命中：治理消费链注释（含 `.opencode/agents/homura.md` 核内路径注记） | 合规 | scan_modules_opencode_ci.txt | — |
| S-05 | `modules/模块0_核适配层/u0_task_subagent_synthesizer.py` | 同 S-01 | 1 命中：合成器注释（核 task 工具 source 锚点） | 合规 | scan_modules_opencode_ci.txt | — |
| S-06 | `modules/模块0_核适配层/exceptions.py` | 同 S-01 | 1 命中：异常 docstring（`opencode serve` 连接语义） | 合规 | scan_modules_opencode_ci.txt | — |
| S-07 | `modules/模块0_核适配层/__init__.py` | 同 S-01 | 1 命中：模块 docstring（"唯一允许接触 OpenCode 核的 Unit"） | 合规 | scan_modules_opencode_ci.txt | — |
| S-08 | `modules/模块0_核适配层/test_u0.py` | 同 S-01 | 2 命中：测试 mock（核事件帧形状） | 合规 | scan_modules_opencode_ci.txt | — |
| S-09 | `modules/模块0_核适配层/test_u0_http_bridge.py` | 同 S-01 | 3 命中：mock 核（本地 HTTP server 模拟核端点） | 合规 | scan_modules_opencode_ci.txt | — |
| S-10 | `modules/模块0_核适配层/test_u0_governance_consumer.py` | 同 S-01 | 1 命中：测试注释（核事件形状对齐） | 合规 | scan_modules_opencode_ci.txt | — |
| S-11 | `modules/模块0_核适配层/test_u0_governance_submission.py` | 同 S-01 | 1 命中：测试注释（活测实证背景） | 合规 | scan_modules_opencode_ci.txt | — |
| S-12 | `modules/模块3_控制面闸门/madoka_compiler.py` | 拓扑 §二 U3 行（声明→Madoka 编译注入）+ §四 S1 行 | 25 命中：编译产物对齐核 permission ruleset 格式（docstring/映射表/`~/.config/opencode/opencode.json` 写回目标） | 合规 | scan_modules_opencode_ci.txt | 配置面注入为 S3a 在册机制（非 HTTP 引用面；S1 实测语义注释） |
| S-13 | `modules/模块3_控制面闸门/provider_mapper.py` | 拓扑 §四 S1 行（provider 映射器）+ §二 U3 行 | 25 命中：核 provider 配置生成（`opencode.json` 备份→注入→验证→回滚链） | 合规 | scan_modules_opencode_ci.txt | 明注"不引用 cherry-studio-v1.9 / opencode 源码，仅依赖标准库"；配置面 |
| S-14 | `modules/模块3_控制面闸门/__init__.py` | 同 S-12 | 4 命中：导出名（`build_opencode_config`/`validate_opencode_config`） | 合规 | scan_modules_opencode_ci.txt | 配置面 API 名 |
| S-15 | `modules/模块3_控制面闸门/u3_control_plane_gate.py` | 同 S-12 | 2 命中：闸门注释（核 permission 语义） | 合规 | scan_modules_opencode_ci.txt | — |
| S-16 | `modules/模块3_控制面闸门/a3_declaration.py` | 同 S-12 | 1 命中：schema 通配语义与核三元组一致性注释 | 合规 | scan_modules_opencode_ci.txt | 契约语义注释 |
| S-17 | `modules/模块3_控制面闸门/rejection_classifier.py` | 同 S-12 | 1 命中：拒绝分类注释（S1 透传分支只读参考） | 合规 | scan_modules_opencode_ci.txt | — |
| S-18 | `modules/模块3_控制面闸门/test_madoka_compiler.py` | 同 S-12 | 22 命中：编译产物结构断言 + 核 wildcard/evaluate 语义测试侧复刻 | 合规 | scan_modules_opencode_ci.txt | 测试域 |
| S-19 | `modules/模块3_控制面闸门/test_provider_mapper.py` | 同 S-12 | 29 命中：配置生成/回滚链测试（tmp `opencode.json`） | 合规 | scan_modules_opencode_ci.txt | 测试域 |
| S-20 | `modules/模块3_控制面闸门/test_s3a_e2e_gates.py` | 同 S-12 | 5 命中：S3a 端到端门测试注释 | 合规 | scan_modules_opencode_ci.txt | 测试域 |
| S-21 | `modules/模块3_控制面闸门/test_a3.py` | 同 S-12 | 1 命中：A3 权限请求回归注释 | 合规 | scan_modules_opencode_ci.txt | 测试域 |
| S-22 | `modules/模块5_独立评测调度/test_gn004_config.py` | 拓扑 §二 U5 行（评测调度）+ 契约引用 | 8 命中：读核配置（`~/.config/opencode/opencode.json`）校验 GN-004 规则 | 合规 | scan_modules_opencode_ci.txt | 测试域；配置面读取 |
| S-23 | `modules/模块5_独立评测调度/test_gn004_permissions.py` | 同 S-22 | 7 命中：核 Permission.evaluate/wildcard 语义测试侧复刻 | 合规 | scan_modules_opencode_ci.txt | 测试域 |
| S-24 | `modules/模块5_独立评测调度/test_s3b_e2e.py` | 同 S-22 | 3 命中：S3b E2E 测试（核配置路径解析） | 合规 | scan_modules_opencode_ci.txt | 测试域 |
| S-25 | `modules/模块10_黑盒真相感知/src/shared/probesRegistry.ts` | f9 三件套人类批准（2026-09-18）+ `public/schema/blackbox/` 契约冻结 | 1 命中：`KRL-HEALTH` 探针（`:78`，以 HTTP 探核 `/api/health`，"既有真相源显式声明"） | 合规（契约在案） | scan_modules_opencode_ci.txt（`:78`） | 探针属黑盒冻结契约（P0 人类裁决 + 1.0.0→1.1.0 契约演进在册）；非 U0 的核健康探测面与「只有 U0 碰核」措辞的关系如需澄清归 C-01（A-01 不自行裁） |
| S-26 | `modules/模块10_黑盒真相感知/src/shared/eventPolicy.ts` | 同 S-25 | 1 命中：注释（核 schema `*.delta` 语义为分类权威） | 合规 | scan_modules_opencode_ci.txt | 注释级 |
| S-27 | `modules/模块10_黑盒真相感知/dist/shared/eventPolicy.d.ts` | 同 S-25 | 1 命中：同 S-26（dist 构建投影） | 合规 | scan_modules_opencode_ci.txt | dist 投影随 src |

**小结**：27/27 逐条分类；核源码导入/复制的证据 = 0；引用面 = U0 边界（11 文件）+ 配置面（U3，10 文件，S3a 在册）+ 测试域（U5，3 文件）+ 授权探针/注释（U10，3 文件，f9 契约在案）。

---

## 六、器械自检（观测动作发生性）

| 项 | 记录 |
|---|---|
| 基准文件确被读取 | SHA256 复算成功（`base_hash.txt`，与冻结值逐字一致） |
| 顶层枚举确发生 | `opencode_top_tree.txt` 输出非空（FILES=46 + DIRS=18 = 64） |
| packages 计数 | 双证：python `PKG_COUNT=32` + `packages_tree.txt`（DIRS=32） |
| git 命令回执 | `git_status.txt`（13 行）/ `git_diff_stat.txt`（diff/stat/numstat/log/diff 内容）在档 |
| 扫描确发生 | 3 次扫描 FILES_SCANNED=370（>0）；MATCH_FILES ∈ {25, 27, 1}；输出落档 |
| 哈希/行取证 | `file_hash_and_fix_evidence.txt`（12 文件）/ `file_mtimes.txt` 在档 |
| 判据两跑（红先证） | `red.txt`（3 变异体全部 `AssertionError`，退出码非 0）/ `green.txt`（全过，退出码 0） |

> 任一自检不成立 → 该项判「当前不可判定」；本次全部成立。

---

## 七、未闭合项与交接口

1. **F-01**（基准件计数修正 30→32）：供 A-00/C-01 同步口径（不属核侧对象偏差）。
2. **T-12**（调试桩违例，无授权来源）：处置（清理或补授权留痕）**不自行执行**；归 C-01/人类裁决 + 执行期闸门 G-f31-1。此前登记：B7（2026-09-02）/ F20（2026-10-05）。
3. **T-10 / T-13**（bun.lock URL-only 差异 / dist_backup 残留）：保留或复原排期归 C-02（均不自行处置）。
4. **KRL-HEALTH 口径边界**（S-25）：与「只有 U0 碰核」措辞的关系如需澄清，归 C-01 备查（契约冻结在案，非新设通道）。
5. **检出限制**：ignored 构建产物路径无 git 追溯面（已在 §四 登记）。
6. **交接口**：C-01 汇总引本分册 §一（F-01）/§四（T-12/T-13/T-10）/§五（S 表）；C-02 清理候选 = T-13（dist_backup）、T-12（stub，须 G-f31-1/G-f31-4）；C-03 收本分册断言与红先证（`test_reports/f31/vb-a/a01/`）。

---

## 八、append 区（修订留痕）

- v1（2026-10-17）：初版——A-01 产出（64 顶层 + 32 packages 全量判定 / 改动痕迹 13 项归因 / 隔离扫描 27 项分类 / F-01 计数修正 / 器械自检与交接口）。

## 域7 · 红先证注入标题
