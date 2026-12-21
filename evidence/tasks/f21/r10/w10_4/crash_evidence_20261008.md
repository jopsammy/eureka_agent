# 崩溃事件取证 —— 2026-10-08 17:13 意外关机（Kernel-Power 41）

> 批：F21 R10 W10-4a2（草稿修订 subagent；证据采集于 2026-10-08 晚）。
> 用途：为 craft 候选 B-76（压测/批量任务资源护栏）与 AGENTS v28 §4.15（资源护栏条款）提供事件级证据。
> 纪律：只读取证（Get-WinEvent / 文件系统检查）；未改任何系统设置、未删任何文件；零进程操作（未 spawn 被测负载）。

## 一、事件摘要

| 项 | 值 |
|---|---|
| 非正常关机时刻 | **2026-10-08 17:13:01**（Event 6008 原文：「上一次系统的 17:13:01 在 2026/10/8 上的关闭是意外的。」） |
| Kernel-Power 41 记录 | **2026-10-08 17:14:27**（RecordId 51451；Provider = Microsoft-Windows-Kernel-Power） |
| 41 属性 | BugcheckCode = 0（属性全零值；无 bugcheck 参数） |
| 41 消息 | 「系统已在未先正常关机的情况下重新启动。如果系统停止响应、发生崩溃或意外断电，则可能会导致此错误。」 |
| 重启判读 | 6005 @ 17:14:38「事件日志服务已启动」；6013 @ 17:14:38「系统启动时间为 12 秒」（⇒ 约 17:14:26 开机） |
| BugCheck（1001） | 窗口内（16:50 起）**无** |
| 干净关机（1074） | 窗口内 **无**（当日 02:21 / 14:17 两次重启有 1074，属干净路径；17:13 无） |
| minidump | `C:\Windows\Minidump` 目录存在但为空（**0 文件**）；`C:\Windows\MEMORY.DMP` **不存在** |

## 二、判读

- Kernel-Power 41 的标准语义 = 「系统已在未先正常关机的情况下重新启动」（系统停止响应、崩溃或意外断电均可能致此）。
- 本例**无 BugCheck（1001）/ 无 minidump / 无 MEMORY.DMP** ⇒ 无注册的蓝屏/转储可查；**归因未定**（不能排除硬件 / 电源 / 驱动 / 内核级挂起等；本取证不做归因结论）。
- 对工程的直接含义 = **预防性护栏**：压测/批量任务按 B-76 加资源护栏（并发 ≤256、连接必超时必关闭、RSS >1GB 或 avail <6GB 即停手上报、join 超时）；**此事件不作为任何被测变更的因果证据**（不归因、不追责）。

## 三、取证命令（复算）

```powershell
# 1) 关机/启动事件链（窗口 = 2026-10-08 16:50 起）
Get-WinEvent -FilterHashtable @{LogName='System'; ID=41,6008,6005,6013,1074,1001; StartTime=(Get-Date "2026-10-08 16:50:00")} -ErrorAction SilentlyContinue |
  Sort-Object TimeCreated | Select-Object Id, ProviderName, TimeCreated, RecordId, Message | Format-List

# 2) 41 事件属性（BugcheckCode 等）
Get-WinEvent -FilterHashtable @{LogName='System'; ID=41} -MaxEvents 1 |
  ForEach-Object { $_.Properties | ForEach-Object { $_.Value } }

# 3) minidump / MEMORY.DMP 检查
Get-ChildItem 'C:\Windows\Minidump' -ErrorAction SilentlyContinue
Test-Path 'C:\Windows\MEMORY.DMP'
```

## 四、原始导出

- `crash_evidence_20261008_raw.json`（本次 Get-WinEvent 导出：41 / 6008 / 6005 / 6013 四事件的 Id / Provider / 时间 / RecordId / 消息 / 属性；UTF-8）。

## 五、边界与未闭合

1. **归因未定**：无转储可查；不排除硬件/电源/驱动/内核级挂起。本取证目的 = 事件存在性与形态的如实登记 + 预防性护栏依据。
2. 事件 41 的 RecordId（51451）与 6008（51429）为 **System 日志当前记录号**，日志回卷后可能变化；复算以命令 + 时间为锚。
