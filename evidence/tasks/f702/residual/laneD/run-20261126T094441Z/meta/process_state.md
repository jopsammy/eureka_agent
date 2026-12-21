# 进程 / 环境 / 资源状态（叶 D）

- **Electron/dev 在跑（面-D/面-E）**：`electron-vite dev` PIDs `26584`、`28108` + electron 进程树（crashpad/gpu/renderer/utility 多）。
  **未停止 / 未重启**，仅做源码编辑；被编辑产品文件 mtime 见 `sha256_after.txt`。
- **未起隔离 live 栈**：R-3 / R-5 / R-12 均以**机制等价**取证（进程内真 `ExecutionApp`+`RouterService`+真 `rm_*`；fake kernel `httpx.MockTransport`）。
  ⇒ **未领用 offset**（`OFFSET_REGISTRY.md` 未新增行），不涉端口 / 清理 / 共享核桥。
- **资源门**：开工时 `avail=7890MB`（> 硬门 6144，< 目标 8192）；未新增重实例。
- **时间墙**：pytest `session/conftest.py`（单用例 ≤30s / 整轮 ≤120s，代码级 `os._exit`）；C1 probe 自带 108s watchdog。全部远低于上限。

## BLOCK-1（共享账本）
- `modules/模块3_控制面闸门/data/submission_events.jsonl` 据 v18 有重复 `sequence`（`gn004-f702-faceE-20261126-02` 两条 `seq=6`）。
- 观测：该文件 mtime 在窗口内 `9:27:00 → 9:49:15` 被**外部**治理消费者推进（非本叶；本叶未执行任何 governance_submit / store 写入）。
- 影响：R-13 / A6 全栈 live 仍受 BLOCK-1 阻；**本叶三条腿均未走 bridge/治理消费**（R-3 机制等价、R-5 合成、R-12 fake kernel）→ **未因 BLOCK-1 失败**，不绕改账本。

## 未触碰证明
见 `untouched_sha256.txt`：`public/**`（93 文件）、`EurekaAgentService.ts`、`u0_http_bridge.py`、`u0_kernel_adapter.py`、
`builtin_tools.py` 的 mtime 均早于本 run 起点（09:44:41Z）→ 本叶未写。
