# F20 B8 收敛压缩 —— 红先证两跑制案卷（C1 busy coalescing / C2 预检去重）

> 变更档：`.trae/documents/20261008_模块0_F20B8收敛压缩.md`；段账输入：`b63d_segmentation.md`。
> 方法：`popper-sword-coding`（红先证两跑制 / 器械自检 / 三值纪律）。

## 一、判据与两跑制证据

| 案 | 判据（观测面 = fetch 路由器计数 / 返回列表） | GREEN（默认 env） | RED（coalesce/dedup = off，= 改前行为） |
|----|----------------------------------------------|-------------------|------------------------------------------|
| B8-CO-1 | 并发两路 `getKernelBusySessionIdsCoalesced` ⇒ 恰一次桥 GET（单飞） | ✅ 1 | ❌ `AssertionError: expected 2 to be 1` |
| B8-CO-2 | TTL 内二次（非并发）调用复用快照 ⇒ 仍一次桥 GET | ✅ 1 | ❌ `expected 2 to be 1` |
| B8-CO-3 | 恒 busy 不得误报 idle + TTL 过期后核真值可见 | ✅ `contains('ses_x')` → 过期后 `[]` | ❌ `expected [] to include 'ses_x'`（改前窗口内即见 fresh idle，判据非恒真） |
| B8-CO-4 | 回退开关 off ⇒ 每调用各发一次 | ✅ 2 | ✅ 2（两跑同绿 = off 分支逐字节回退） |
| B8-DD-1 | 同子两次停止一个周期 ⇒ 预检腿② 仅一次桥查询 | ✅ 1 | ❌ `expected 2 to be 1` |
| B8-DD-2 | 回退开关 off ⇒ 两次停止各跑预检 | ✅ 2 | ✅ 2（两跑同绿） |

- **GREEN**：`Tests 6 passed (6)`（`green.log`）。
- **RED**：`Tests 4 failed | 2 passed (6)`（`red.log`）——4 条 `AssertionError` 证明判据有区分力（非恒真）。
- 说明：改前代码（无 `getKernelBusySessionIdsCoalesced` 导出）下测试亦红（import undefined）；上表 RED 用「off = 改前行为」反事实运行，为更强的区分性证据。

## 二、器械自检（观测动作发生性）
- 观测面为 `vi.spyOn(globalThis, 'fetch')` 路由器计数 + 函数返回列表；路由器未匹配 URL 抛错（防静默假绿）。
- 每案均附「观测动作发生性」断言（返回列表在场 / 计数 >0）。
- **tsgo 器械负控**（`tsgo_node_negcontrol.txt`）：追加类型错误 ⇒ exit 2 + 错误行含本文件；SHA256 改前==恢复后；恢复复跑 exit 0。

## 三、复算命令（PowerShell，经 python subprocess 调 pnpm/node，遵 AGENTS.md 工具链约束）
```powershell
cd d:\eureka_agent\test_reports\f20_live\b6\b8
python run_b8.py green      # 期望 exit 0：Tests 6 passed
python run_b8.py red        # 期望 exit 1：Tests 4 failed | 2 passed
python run_b8.py affected   # 期望 exit 0：Test Files 8 passed / Tests 107 passed
python run_b8.py tsgo node  # 期望 exit 0
python run_b8.py tsgo web   # 期望 exit 0
python tsgo_negcontrol.py   # 期望 exit 0：负控非 0 + 恢复一致 + 净跑 0
```

## 四、红归因锚注（判据自身缺陷排除）
- B8-CO-1/2/DD-1 的红为 `expected N to be 1`：注入确定（env off 使分支确定性回退到「每调用一发」），非概率；观测面为路由器计数（可复算）。
- B8-CO-3 的红为 `expected [] to include 'ses_x'`：证明「TTL 窗口内合并快照」与「每调用直取 fresh」是两种可区分行为，判据非恒真。
