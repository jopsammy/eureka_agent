---
name: react-best-practices
description: "React 性能优化规则集（源自 Vercel Engineering 官方指南，MIT；已裁剪为 Electron + React 19 渲染层适用版本：剔除 Next.js/SSR/RSC 专属，62→48 条）。编写、审查或重构 React 代码时按影响优先级应用：消除瀑布、bundle 体积、客户端数据获取、重渲染优化、渲染性能、JS 微优化与进阶模式。Use when writing, reviewing, or refactoring React code for performance — re-render optimization, bundle size, async patterns, rendering performance — in Electron or browser renderers."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
  source: "Vercel React Best Practices guide (MIT), pruned 62 -> 48 rules for Electron + React 19 renderer scope (eureka f33 conversion, 2026-10-19)"
---

# React Best Practices（Electron + React 19 适用版）

性能优化规则集，源自 Vercel Engineering 官方指南（MIT）。本版已按本项目适用范围裁剪：**原版 62 条 → 本版 48 条**，剔除 Next.js / SSR / RSC 专属项（server-* 8 条、hydration ×2、script-defer、Next API routes、next/dynamic、SWR 专属）。

> 适用范围注记：本项目为 Electron + React 19 渲染层（模块8 IDE 协同面 / cherry 渲染层薄挂点），无 Next.js 服务端、无 SSR/RSC。保留规则中若出现 Next.js 风格示例，仅示意原理，落位时按本地运行时（Electron renderer）适配。

## When to Apply

Reference these guidelines when:

- Writing new React components or renderer UI
- Implementing data fetching (client-side)
- Reviewing code for performance issues
- Refactoring existing React code
- Optimizing bundle size or load times

## Rule Categories by Priority

| Priority | Category | Impact | Prefix |
|----------|----------|--------|--------|
| 1 | Eliminating Waterfalls | CRITICAL | `async-` |
| 2 | Bundle Size Optimization | CRITICAL | `bundle-` |
| 3 | Client-Side Data Fetching | MEDIUM-HIGH | `client-` |
| 4 | Re-render Optimization | MEDIUM | `rerender-` |
| 5 | Rendering Performance | MEDIUM | `rendering-` |
| 6 | JavaScript Performance | LOW-MEDIUM | `js-` |
| 7 | Advanced Patterns | LOW | `advanced-` |

## Quick Reference

### 1. Eliminating Waterfalls (CRITICAL)

- `async-defer-await` - Move await into branches where actually used
- `async-parallel` - Use Promise.all() for independent operations
- `async-dependencies` - Use better-all for partial dependencies
- `async-suspense-boundaries` - Use Suspense to stream content

### 2. Bundle Size Optimization (CRITICAL)

- `bundle-barrel-imports` - Import directly, avoid barrel files
- `bundle-conditional` - Load modules only when feature is activated
- `bundle-defer-third-party` - Load analytics/logging after initial render
- `bundle-preload` - Preload on hover/focus for perceived speed

### 3. Client-Side Data Fetching (MEDIUM-HIGH)

- `client-event-listeners` - Deduplicate global event listeners
- `client-passive-event-listeners` - Use passive listeners for scroll
- `client-localstorage-schema` - Version and minimize localStorage data

### 4. Re-render Optimization (MEDIUM)

- `rerender-defer-reads` - Don't subscribe to state only used in callbacks
- `rerender-memo` - Extract expensive work into memoized components
- `rerender-memo-with-default-value` - Hoist default non-primitive props
- `rerender-dependencies` - Use primitive dependencies in effects
- `rerender-derived-state` - Subscribe to derived booleans, not raw values
- `rerender-derived-state-no-effect` - Derive state during render, not effects
- `rerender-functional-setstate` - Use functional setState for stable callbacks
- `rerender-lazy-state-init` - Pass function to useState for expensive values
- `rerender-simple-expression-in-memo` - Avoid memo for simple primitives
- `rerender-move-effect-to-event` - Put interaction logic in event handlers
- `rerender-transitions` - Use startTransition for non-urgent updates
- `rerender-use-ref-transient-values` - Use refs for transient frequent values
- `rerender-no-inline-components` - Don't define components inside components

### 5. Rendering Performance (MEDIUM)

- `rendering-animate-svg-wrapper` - Animate div wrapper, not SVG element
- `rendering-content-visibility` - Use content-visibility for long lists
- `rendering-hoist-jsx` - Extract static JSX outside components
- `rendering-svg-precision` - Reduce SVG coordinate precision
- `rendering-activity` - Use Activity component for show/hide
- `rendering-conditional-render` - Use ternary, not && for conditionals
- `rendering-usetransition-loading` - Prefer useTransition for loading state
- `rendering-resource-hints` - Use React DOM resource hints for preloading

### 6. JavaScript Performance (LOW-MEDIUM)

- `js-batch-dom-css` - Group CSS changes via classes or cssText
- `js-index-maps` - Build Map for repeated lookups
- `js-cache-property-access` - Cache object properties in loops
- `js-cache-function-results` - Cache function results in module-level Map
- `js-cache-storage` - Cache localStorage/sessionStorage reads
- `js-combine-iterations` - Combine multiple filter/map into one loop
- `js-length-check-first` - Check array length before expensive comparison
- `js-early-exit` - Return early from functions
- `js-hoist-regexp` - Hoist RegExp creation outside loops
- `js-min-max-loop` - Use loop for min/max instead of sort
- `js-set-map-lookups` - Use Set/Map for O(1) lookups
- `js-tosorted-immutable` - Use toSorted() for immutability
- `js-flatmap-filter` - Use flatMap to map and filter in one pass

### 7. Advanced Patterns (LOW)

- `advanced-event-handler-refs` - Store event handlers in refs
- `advanced-init-once` - Initialize app once, not per mount
- `advanced-use-latest` - useEffectEvent for stable callback refs

## How to Use

- 按需读取 `rules/<rule-name>.md`：每条含原理、反例/正例与影响量化。
- 优先级顺序 = 影响顺序；优先应用高影响类别。
- 与 `code-review` skill 配合：React 组件审查时按此规则集深查（见 `code-review/references/code-checklist.md` 的 React & Performance Deep Reference 节）。

## Removed Rules（已剔除，防误引）

`async-api-routes`、`bundle-dynamic-imports`、`client-swr-dedup`、`server-after-nonblocking`、`server-auth-actions`、`server-cache-lru`、`server-cache-react`、`server-dedup-props`、`server-hoist-static-io`、`server-parallel-fetching`、`server-serialization`、`rendering-hydration-no-flicker`、`rendering-hydration-suppress-warning`、`rendering-script-defer-async` —— Next.js / SSR / RSC 专属；如未来引入对应运行时再回源补取。
