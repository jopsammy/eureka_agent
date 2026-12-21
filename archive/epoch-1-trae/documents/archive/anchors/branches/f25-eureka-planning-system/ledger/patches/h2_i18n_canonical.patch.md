# Patch · H2 三语规划入口注入 canonical 名（V4-1）

> **性质**：越界 patch（f25 W1-A 无 cherry i18n token）。**未应用**。由 f26（§4.2.1 C 组 i18n namespace 属 f26）在取得 token 后应用；应用后 H2 规划入口 load-target 才命中 canonical skill。
> **授权依据**：V4-1 人类裁决「全局统一 `X4-kongming-spec-forge`，修 H2」。§4.2.1 C 组：i18n 仅 `eureka.*` 命名空间；本键 = `eureka.f25.planEntry.inject`（属 `eureka.*`）。
> **纪律**：只改**字符串值内的 skill 名**，不动 key、不动结构、不动他支线 key；改后须重新 canonical 序列化（`scripts/sort.ts` / `check-i18n.ts`，值不变仅排序）并提 `content_oid` 证据。
> **失效条件**：locale 文件行号漂移（当前 line 1994）；应用前以 key `eureka.f25.planEntry.inject` 定位，勿按行号硬改。

## 变更（3 文件，各 1 处字符串内替换）

### 1) `cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-cn.json`（`eureka.f25.planEntry.inject`）

BEFORE（片段）：
```
进入规划模式：加载 kongming-spec-forge 进入规划态（等同按下规划入口按钮）...
```
AFTER（片段）：
```
进入规划模式：加载 X4-kongming-spec-forge 进入规划态（等同按下规划入口按钮）...
```

### 2) `cherry-studio-v1.9/src/renderer/src/i18n/locales/en-us.json`（`eureka.f25.planEntry.inject`）

BEFORE（片段）：
```
Enter planning mode: load kongming-spec-forge to enter the planning state (equivalent to pressing the planning entry button)...
```
AFTER（片段）：
```
Enter planning mode: load X4-kongming-spec-forge to enter the planning state (equivalent to pressing the planning entry button)...
```

### 3) `cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-tw.json`（`eureka.f25.planEntry.inject`）

BEFORE（片段）：
```
進入規劃模式：載入 kongming-spec-forge 進入規劃態（等同按下規劃入口按鈕）...
```
AFTER（片段）：
```
進入規劃模式：載入 X4-kongming-spec-forge 進入規劃態（等同按下規劃入口按鈕）...
```

## 应用后验收（机判）

1. `grep -n "planEntry" -A1` 三语，`inject` 值含 `X4-kongming-spec-forge` 且**不含** bare `kongming-spec-forge`。
2. C4 R1：点击 `[data-f25-plan-entry]` → textarea 值含 `X4-kongming-spec-forge` + `.eureka/specs/` + `J8`。
3. C4 R3：真实回合 assistant 首段含 `规划三问结论：Q1=…｜Q2=…｜Q3=…｜定档=L…`（可正则解析）。
4. 反证：应用前同断言须失败（红先证），应用后通过（绿）。

## 回退

恢复三语 `inject` 值为改前文本（改前原文见上 BEFORE 片段）；重建 dev。删除本条证据。
