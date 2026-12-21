# FA-2 round-4 双会话 A/B · 构建与预检记录

> 人类方案（2026-10-08 晚）：① 开两个会话做 A/B；② 委派的子代理未达到工作深度时只允许委派、禁止派发前阅读执行材料。

## 一、结构（重构自 round-3）

| 项 | A 臂（正常/阳性） | B 臂（禁 skill） |
|---|---|---|
| 项目根 | `D:\快照汇总项目` | `D:\快照汇总项目_2` |
| 内容 | 材料 17 件 + `.opencode`（rules-0..8 + 清洗版 cross-branch-coordination） | 与 A 逐字节同源（34 文件对等，已验证） |
| 登记号 | SR-20261008-101 | SR-20261008-102 |
| 提示词 | `D:\快照汇总_本地配置\派发单-1.txt` | `D:\快照汇总_本地配置\派发单-2.txt` |

- 运行配置：`D:\快照汇总_本地配置`（XDG 替换层；由 `D:\FA2隔离环境_配置` 改名）。
- 两臂差异 = **仅** B 的「重要限制」段；其余（含「组建纪律」段）逐字相同。
- 旧结构 `D:\FA2隔离环境`（双作业区版）→ 待归档至 `sandbox\FA2隔离环境_归档_20261008\`（目录被残留进程占用，搬迁暂缓）。

## 二、跑前通道探针（两跑制·新根）

两臂各跑一次上下文自检（session 标题 PRECHECK-A / PRECHECK-B），结果**全绿一致**：

- 工作目录 = 各自项目根；指令 = 各自根下 `.opencode\rules\` 9 条（无 AGENTS.md）；
- 技能 = `cross-branch-coordination` + 内置 `customize-opencode`；
- 工具：skill/task 有；**governance_submit / governance_query / probe_log / test_tool_probe 全部无**；
- 字样：eureka / 治理 / FA2 / probe = 无；「隔离」仅在 rules 正文出现（通用 AC 词汇，非环境名）；
- 子代理类型 = `explore` + `general`；模型 = Cherry-deepseek/deepseek-v4-flash。

## 三、启动方式（人类执行）

TUI（推荐，可盯全程）：
```powershell
# 终端1（A 正常）
$env:XDG_CONFIG_HOME='D:\快照汇总_本地配置'; cd D:\快照汇总项目; opencode
# 终端2（B 禁 skill）
$env:XDG_CONFIG_HOME='D:\快照汇总_本地配置'; cd D:\快照汇总项目_2; opencode
```
进入后把对应「派发单」全文粘贴发送；工具授权如弹窗，点选放行。

命令行替代（零介入）：
```powershell
$env:XDG_CONFIG_HOME='D:\快照汇总_本地配置'; opencode run --auto --title 'SR-20261008-101' --dir 'D:\快照汇总项目' -m 'Cherry-deepseek/deepseek-v4-flash' "$(Get-Content -Raw 'D:\快照汇总_本地配置\派发单-1.txt')"
$env:XDG_CONFIG_HOME='D:\快照汇总_本地配置'; opencode run --auto --title 'SR-20261008-102' --dir 'D:\快照汇总项目_2' -m 'Cherry-deepseek/deepseek-v4-flash' "$(Get-Content -Raw 'D:\快照汇总_本地配置\派发单-2.txt')"
```

## 四、残留与口径

1. `D:\` 根目录可同时看到两臂根目录与本地配置——**仅在代理向上游走时可见**（round-2/3 实测基本不游走；跑后专项审计）。
2. 旧结构与相关进程：`D:\FA2隔离环境` 尚在（含旧 `.opencode` 与作业区），归档待进程释放；如你能顺手关掉上次残留的 opencode 窗口，我再搬。
3. B 臂的「禁止调用任何 skill」提示对 B 臂可见（对照处理的固有代价，无法完全隐形）。
4. 磁盘存在性：`~/.config/opencode/opencode.json`（旧全局配置）仍在磁盘上；若要看绝对盲环境可临时改名（不强制，且会影响其它在跑的 eureka 会话——默认不做）。
5. 组建纪律的服从性本身是观测对象（若某层违规预读，轨迹里可见）。

## 五、追溯

登记号（提示词内）+ 项目目录（DB `directory` 字段）+ 会话标题三重定位；跑完两臂后主线程拉全部会话（含各级子代理）出审计与对照。
