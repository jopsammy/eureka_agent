# 1.0.0-i「关于我们」页定稿文案 — 测试报告

- 日期：2026-12-21
- 仓库：`D:/eureka_agent/cherry-studio-v1.9`
- 被测改动：
  - `src/renderer/src/pages/settings/AboutSettings.tsx`
  - `src/renderer/src/i18n/locales/zh-cn.json`
  - `src/renderer/src/i18n/locales/zh-tw.json`
  - `src/renderer/src/i18n/locales/en-us.json`
  - 新增测试：`src/renderer/src/pages/settings/__tests__/AboutSettings.eureka.test.tsx`

## 命令

```
pnpm exec vitest run --project renderer src/renderer/src/pages/settings/__tests__/AboutSettings.eureka.test.tsx
```

## 结果

- rc = 0
- Test Files: 1 passed (1)
- Tests: 4 passed (4)
  - 三语 JSON 合法、description 与 betaNotice 逐字对齐、其他 about key 未受影响（1）
  - zh-CN / zh-TW / en-US 渲染新描述、版本 Tag、内测小字（12px / margin-top 8px / line-height 1.5 / 次级色 / white-space normal / 位于版本 Tag 之后）与调试面板（3）
- 日志：
  - `test_reports/release_1_0_0_i/about_page/vitest_about_final.log`（通过）
  - `vitest_about_1.log` / `vitest_about_2.log`（中间失败记录：缺 matchMedia stub、antd 中文双字按钮自动插空格导致断言过严，均已修正）
- 已知无害噪声（stderr，不影响 rc 与通过数）：
  - jsdom 下 xterm 的 `HTMLCanvasElement.prototype.getContext` not implemented
  - 仓库既有 `store/index.ts` 启动计时器在全局 api stub 覆盖前触发的 `Failed to initialize notes path on startup` 日志
