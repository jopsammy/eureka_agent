# rebuild_dev58 证据（2026-11-18 10:43）

> 目标：精确重启 dev-58（完整 electron/vite/main 重建，默认 prokaryon），验证 main bundle
> 已含 parentCherry 修复；保留运行，不跑 MDLT。
> 证据目录：`test_reports/session_paging_fix/mdlt_0_concurrency/rebuild_dev58/20261118_104326/`

## 1. 精确终止（旧树）

| 对象 | PID | 方式 |
|---|---|---|
| dev-58 start_dev supervisor | 10936 | `taskkill /PID 10936 /T /F`（树：bridge 32832 / vite 1136 / electron 28504 / b7 21492 等） |
| 旧 prokaryon 内核（round-1 手工起，缺 provider env） | 34680 | `taskkill /PID 34680 /T /F`（含 shard 29476） |

端口释放耗时 **1.3s**（5231/9391/23391/8770/23336 全释放）。未按名杀，未触碰其他进程。

## 2. 新启动（offset 58 / 默认 prokaryon / --no-kill / hidden）

`EUREKA_SPECTRUM_OFFSET=58 python start_dev.py --no-kill`

| 对象 | 新 PID | 端口 |
|---|---|---|
| start_dev supervisor | **15292** | — |
| vite | 33308 | 5231 |
| electron main（api+cdp owner） | 12936 | 23391 / 9391 |
| U0 bridge | 21836 | 8770 |
| prokaryon 内核（owned=true reused=false） | **9712** | 23336 |

- 就绪耗时 **25.8s**（≤120s，未超墙）。
- 内核由 start_dev 以正确 provider env 重起：`provider_credential_present=true`。
- 桥 sidecar：`kernelBaseUrl=http://127.0.0.1:23336`，`pid=21836`。
- runtime_ports：`kernel=23336`，`pid=12936`，`spectrumOffset=58`。

## 3. main 构建验证（out-offset-58/main/index.js）

| 项 | 修前（10:15 构建） | 修后（10:43:47 构建） |
|---|---|---|
| mtime | 2026-11-18 10:15:49 | 2026-11-18 10:43:47 |
| size | 26,678,198 | 26,682,108 |
| `parentCherrySessionId` 命中 | **0** | **21** |
| `parentCherryId` 命中 | 0 | **15** |

## 4. 其他判据

- kernel `GET /healthz`：`ok=true ready=true`（pid 9712）。
- bridge `GET /healthz`：200，`kernelChannel=up`。
- **4096 FREE**（未起旧核）。
- madoka：`enabled=true, mode=eureka, phase=eureka`（43/43 capability）。
- 新增 main 日志：`kernel mirror registration started`（新 bundle 生效）。

## 5. 独立验证（只读，exit 0）

`verify_dev58.py` → `verify_result.json`：15/15 checks PASS，`status=PASS`。
`restart_dev58.py` 本身在最终 `print` 时触发 GBK 编码异常（D-T2 显示缺陷），但其
`result.json` 已先落盘且 `status=PASS`；已给脚本补 `stdout.reconfigure(utf-8)`。

## 6. 观察 / 风险（不属本轮修复，交主线程决断）

新 dev 日志出现（预存在，非本轮引入）：

```
kernel mirror list: v2 /api/session unavailable, fallback to legacy /session?limit
kernel mirror gap heal: list source unreachable { error: 'kernel session list HTTP 400' }
```

实测：prokaryon `GET /session?limit=3000` → **400**（核校验 `limit 1..200`），
`limit=200` → 200。Cherry 冷启动 reconcile / gap-heal 使用
`EUREKA_KERNEL_MIRROR_LEGACY_LIMIT`（默认 3000）→ 冷回填与缺口自愈的**全量列表源失效**；
热委派扫描用 `KERNEL_MIRROR_PAGE_LIMIT=200`（可用）。出生 SSE 主路径不受影响。

对 B live 的影响：若场景依赖「SSE 丢弃 → reconcile 自愈」，冷列表源 400 会阻断自愈。
可选缓解（未执行，留主线程）：`EUREKA_KERNEL_MIRROR_LEGACY_LIMIT=200` 或改为 200 分页。
`GET /session/:id`（fetch 单会话）实测正常，parentCherry 读面可用。
