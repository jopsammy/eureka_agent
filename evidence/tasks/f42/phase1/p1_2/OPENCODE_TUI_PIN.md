# P1.2 — opencode TUI 语义参照版本 pin

- **包名**：`@opencode-ai/tui`（opencode 仓库内 `packages/tui`）
- **版本**：`1.18.11`（读取自 `D:\eureka_agent\opencode\packages\tui\package.json` 的 `"version"` 字段）
- **参考仓库 commit**：`1882c33827cf0ce5c948b69ab5a87ed8f6790cf8`（branch `dev`，commit date 2026-08-02；`git rev-parse HEAD` 实测）
- **参考路径**：`D:\eureka_agent\opencode\packages\tui\`
- **pin 时间**：2026-11-26

## 语义参照范围（P1.2 采用）

- 通用交互模型：分区布局（主内容区 + 状态栏）、流式 transcript、虚拟滚动、按键驱动的视口移动。
- 中文/CJK 宽度处理（宽字符占 2 列、按显示宽度换行）。
- 主题/键位/命令的**通用**交互形态（本叶只落布局/滚动/CJK 基础，命令/输入属 P1.3）。

## 明确排除（不复刻）

- opencode TUI 的 IDE 特性：编辑器面板、diff 视图、文件树、PTY 终端、LSP 集成等。
- 本模块（模块16）不复刻 eureka GUI 的 IDE 面；eureka 特有语义（档位/治理/后端口/裁决/集群树）按本工程 spec 另行实现。

## 诚实边界

- 由于 `opencode/` 为本地参考检出（非 crate 依赖），版本 pin 以**工作树 `package.json` 的 `1.18.11` + 当前 `git HEAD` commit** 为准；`package.json` 的 version 与 commit tag 之间没有强制一一对应关系（monorepo 工作树现状），此处如实记录两项事实，不臆造 tag。
- 本叶只做**语义借鉴**（布局/滚动/CJK 手法），不复制 opencode TUI 源码；实现为独立 Rust/ratatui。
