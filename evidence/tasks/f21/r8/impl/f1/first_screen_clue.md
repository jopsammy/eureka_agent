# 首屏偶发失败线索调查（F21 R8 收尾批 F1 · 待修项 4）

- **任务口径**：调查，不强制出修复；若根因 = onboarding/资源态，seed 后应自证；若有独立产品竞态线索，登记证据（不硬修）。
- **证据源**：`test_reports/f21/r8/demo/archived/B/`（v10 自迭代实例 `self-iteration-20000` 日志 tail / app 日志 tail）+ `demo/demo_report.md` §2.3 第 4 点 + 对照 `archived/A/`（dev-100 正常）。
- **日期**：2026-10-07（调查时点）。

## 一、现象（复述）

- v10 自迭代实例：`start_dev_self-iteration-20000.log.tail:844` → `05:42:18 (+205.8s) module-top 等待超时（180s）——渲染层未能完成首屏加载`。
- 同期 dev-100 实例正常完成首屏（`archived/A/start_dev_dev-100.log.tail:370-371 / 1574-1575`：`[bb-probe] module-top {"path":"/"}` + `module-top 已出现`）。

## 二、证据链（file:line 摘录）

| # | 证据 | 位置 | 读法 |
|---|---|---|---|
| E1 | 主进程健康：DB 全量迁移完成 | `archived/B/start_dev_self-iteration-20000.log.tail:151-213`（`All data migrations completed successfully` :211 / `Database initialized successfully` :212） | 排除「主进程起不来 / DB 卡死」 |
| E2 | runtime_ports 已落盘 | 同上 `:215-218`（`runtime_ports.json written`，cdp 29333） | 排除「实例未到记录点」 |
| E3 | 渲染层 Redux store 始终未就绪（级联 timeout） | 同上 `:221-259`、`:324+`、`:426+`、`:564+`（`ReduxService Failed to select store value: Timeout waiting for Redux store to be ready` / `ApiServerUtils Failed to get providers from Redux store`） | 渲染层 JS 未完成引导——主进程侧等待渲染层 store 注册 |
| E4 | 首屏等待终结于 180s 超时 | 同上 `:844` | start_dev 侧判据 `module_top` 事件未收到 |
| E5 | **窗口内有并发渲染层编辑触发的 HMR `page reload`** | 同上 `:219-220`：`05:39:14 (+21.2s) vite (client) page reload src/services/messageStreaming/burstRevealScheduler.ts` + `hmr update /src/assets/styles/tailwind.css` | `burstRevealScheduler.ts` **非本批/R8/F21 写面文件**——同类并发分支编辑；实例 vite 与全源树共享 watch（同一 checkout），冷启动窗口内一击 page reload 可中断首屏模块加载 |
| E6 | 同窗口 baseline 亦有 HMR 干扰先例 | `demo_report.md` E3（04:26–04:37 baseline timeOrigin 变化，归因并行分支编辑） | 跨实例同一机制的环境证据 |
| E7 | 案 B 时序：v10 为该轮第 10 次 spawn，环境资源态与并发编辑同在 | `demo_report.md` §2.4（实 spawn 10 次）+ E3/E4 | 环境/资源竞争假设的上下文 |

## 三、判定（三值）

- **根因假设（高置信线索）**：**环境竞争类——并发渲染层编辑触发的 HMR `page reload` 落入自迭代实例冷启动窗口，打断首屏引导**；与 onboarding/provider（R8-2b 修复面）**无因果链**（首屏失败发生在 onboarding 之前——渲染层 JS 未运行到 Redux store 注册）。
- **待排除项**：`GlobalEventStream connect failed HTTP 500` 循环（:302+）为渲染层未就绪的**伴随症状**（依赖渲染层/桥就绪的消费者），非独立根因证据。
- **三值结论**：`当前不可判定（已登记线索）`——不硬修（任务口径）；**验证路径**：收尾演示批在「零并发编辑 + 资源平稳」窗口复跑自迭代点火（seed 携带后直达主界面），若复现再以「对照 dev-100 同窗」+ CDP 渲染层 console 取证升级判定。
- **注**：R8-2b seed 修复解决的是「实例可用性形态」（跳过 onboarding/有 provider），与首屏加载失败不同层；seed 后若首屏仍偶发，本条线索即为第一归因候选。

## 四、复算命令

```powershell
# 尾 20 行（module-top 超时）
python -c "import io;print(''.join(io.open(r'test_reports/f21/r8/demo/archived/B/start_dev_self-iteration-20000.log.tail',encoding='utf-8',errors='replace').readlines()[-20:]))"
# HMR page reload 行
Select-String -Path "test_reports/f21/r8/demo/archived/B/start_dev_self-iteration-20000.log.tail" -Pattern "page reload|module-top"
# 对照 dev-100 正常首屏
Select-String -Path "test_reports/f21/r8/demo/archived/A/start_dev_dev-100.log.tail" -Pattern "module-top"
```
