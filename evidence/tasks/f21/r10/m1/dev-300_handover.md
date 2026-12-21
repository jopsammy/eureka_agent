# M1 批交付 · dev-300 浅隔离实例（供人类辨识与上手）

- 拉起时刻：2026-10-08 19:23:21（start_dev 计时起点）；端口全链路就绪 19:23:35；渲染层可交互（module-top）19:23:51
- 拉起方式：`EUREKA_SPECTRUM_OFFSET=300` + `python start_dev.py --no-kill`（隐藏窗，CREATE_NO_WINDOW；launcher = `m1/m1_spawn_dev300.py`）
- 形态：**浅隔离共享态**（口偏移 300；共享核 4096 + 共享桥 8770 = F20 现有，attach 复用，**勿夺**）

## 实例进程树（root = start_dev PID 16088）

```
16088 python  start_dev.py --no-kill            ← 本实例编排（隐藏窗；保留运行 = 本交付）
 13864 node    npm-cli.js run dev
  23740 cmd     npm run generate:openapi && dotenv electron-vite dev
   21724 node    dotenv-cli electron-vite dev
    21928 cmd     electron-vite dev
     24064 node    electron-vite.js dev          ← vite dev server
      13704 electron  out-offset-300\main\index.js  ← 主进程（API Server / CDP owner）
```

## 端口清单（本实例口 + 共享面归属）

| 端口 | 归属 | 说明 |
|---|---|---|
| 5473 | PID 24064（本实例 vite） | 渲染层 dev server；实测 HTTP 200 |
| 9633 | PID 13704（本实例 electron） | CDP；实测 `/json/version` 正常 |
| 23633 | PID 13704（本实例 electron） | API Server（实际口） |
| 8770 | PID 19800（**F20 共享桥**，attach） | 共享面：勿杀勿清场 |
| 4096 | PID 15064（**F20 共享核**，attach） | 共享面：勿杀勿清场 |

## 落点

- 日志：`test_reports/start_dev_dev-300.log`（实例全量日志）、`test_reports/f21/r10/m1/dev-300_launcher_stdout.log`
- 运行时事实：`test_reports/runtime_ports_dev-300.json`（instanceTag=dev-300，spectrumOffset=300）
- 实例目录：`test_reports/instances/dev-300/`（userData + bridge sidecar + 守护事件）
- 登记：`test_reports/instances/OFFSET_REGISTRY.md`（offset 300 领用行）

## 验收证据（本批实测）

- `start_dev_dev-300.log`：`端口谱：vite=5473 cdp=9633 api=23633 kernel=4096 bridge=8770`；`共享模式：检测到已健康桥（口 8770）→ attach 复用`；`核口 4096 已在监听（共享复用，不清场）`；`端口全链路就绪`；`渲染层可交互`
- sidecar `test_reports/instances/dev-300/logs/bridge_instance.json`：bridgePort=8770、pid=19800、kernelBaseUrl=http://127.0.0.1:4096、instanceTag=dev-300
- runtime_ports_dev-300.json：ports={vite:5473, cdp:9633, api:23633, kernel:4096, bridge:8770}

## 停止方式（如需要）

- 以本实例树为限：关闭 dev-300 窗口，或按端口/本树 PID 受控终止（**禁止**按进程名全局清场；**禁止**触碰 8770 / 4096）。
