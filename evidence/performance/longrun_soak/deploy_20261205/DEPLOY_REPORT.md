# PACK-HR 修复 + 受控重启部署 · 执行记录（2026-12-05）

- 执行者：独立部署叶（主线程委派；未向下委派；开工已显式调用 G0）
- 授权（人类 2026-12-05）：① 修 PACK-HR 一行；② 受控重启共享栈加载长跑修复；③ 部署后按 `DEPLOYMENT_PLAN.md` V7 复算
- 现状：**已加载新码并 healthy；不宣称全局闭合**。部署后复算仅做轻量项；完整 1M/99k 与真实模型回合归人类/主线程。

## 1. PACK-HR（已修 + 校验）

- 改动：`cherry-studio-v1.9/scripts/before-pack.js` `RUNTIME_MODULES` 在 `'模块3_控制面闸门'` 后新增一行 `'模块5_独立评测调度',`（唯一一行）。
- 校验（`pack_hr_validate.log`，校验器 `validate_pack_hr.py`）：
  - `node --check before-pack.js` → rc=0，stdout/stderr 空。
  - `RUNTIME_MODULES` 含 `模块5_独立评测调度` = true。
  - 桥裸导入 `u0_http_bridge.py:11166` `from 模块5_独立评测调度 import u5_review_scheduler` 名字逐字节一致。
  - 整体 ok=true、errors=[]。
- 变更档：`.trae/documents/20261205_模块0_PACK-HR打包模块5缺口修复.md`
- 未执行 electron-builder / 未产安装包。

## 2. 模块12 dist 重建（成功）

- `npm run build`（经 Python subprocess 调 npm.cmd，无可见窗）：**rc=0，14.1s**。
- dist/index.js mtime：2026-11-27 12:01:43 → **2026-12-05 11:04:48**（新于 `src/domain/forest.ts` 05:18:16）。
- 日志：`mod12_build.log`；结果：`build_mod12_result.json`。

## 3. 受控重启（核 + 桥 + app）

### 3.1 现场基线（before）
- start_dev 3004（--replace --foreground）/ electron-vite 6640 / electron 23092；vite 5173 / cdp 9333 / api 23334。
- 共享核 23336 = 37500（start 01:30:29，guardian 35856）；共享桥 8770 = 27576（start 02:54:31，standalone 36964）；HSG 8779 = guardian 452 / listener 39180。
- 修复文件 mtime 03:13–08:27；核 01:30 / 桥 02:54 **均早于**修复 → 基线未加载。

### 3.2 步骤与结果
1. **备份**：`status_before.json` / `pids_before.txt` / `runtime_ports_before.json` / `kernel_instance_before.json` / `bridge_instance_before.json`。
2. **停 app**：`start_dev --stop` → killed=[start_dev child 3004, dev(owned) 6640]；app 口释放；共享核未动。
   - **观察（重要）**：桥 standalone 36964/27576 实为 start_dev child(3004) 树后代，被 `taskkill /T` 连带停止（`owned=false` 仅语义归属，非进程树隔离）。故桥需按 fallback 手动拉起。
3. **重启核**：`Stop-Process -Id 37500`（仅核，guardian 35856 未动）→ guardian ≤15s 拉起 **17016**（start 11:06:02），`/healthz` 200。新 pid≠37500 ✔；start 11:06 > time_wall_grant.py 08:27 ✔。
4. **重启桥**：原桥已被步骤2连带停止 → 按 fallback 用捕获命令（`u0_bridge_standalone ... --env EUREKA_KERNEL_BACKEND=prokaryon --env EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336`）经 `u0_bridge_standalone.launch_detached` 拉起；随后 `start_dev --replace` 又重建一次，最终 **bridge=26520**（start 11:07:45，guardian 30800→parent 31912），`/healthz` 200、`kernelChannel=up`。start 11:07 > u0_http_bridge.py 07:27 ✔。
5. **启 app**：`start_dev --replace`（detached；原为 --foreground，**差异已记录**）→ elapsed 31.7s，`--status --json` = **healthy**；kernel 17016 reused=true、bridge 26520 owned=false。
6. **森林 dist**：dist 重建于 11:04:48，app dev build 于 11:07:48 之后启动 → 加载新 dist（mtime 判据）；UI 实际渲染/audit 行为未做点选确认（残差）。

### 3.3 前后对照
| 组件 | before | after | 新码？ |
|---|---|---|---|
| 核 23336 | 37500 (01:30:29) | **17016 (11:06:02)** | 是（>08:27） |
| 桥 8770 | 27576 (02:54:31) | **26520 (11:07:45)** | 是（>07:27） |
| HSG 8779 | 452 guardian / 39180 listener | 452 guardian / 39180 listener | 不属本次修复 |
| app | 3004/6640/23092 | 31912 child (electron 11:07:59) | 是 |
| vite/cdp/api | 5173/9333/23334 | 5173→23068 / 9333,23334→33104 | 是 |

## 4. 部署后验证（轻量）

- 核 `/healthz` ×5：全 200，p50 **3.05ms**（首样 40.3ms 冷，其后 ~2.8–3.1ms）→ D2 缓存生效。
- 核 `/session/status`：200，51795B，**首请求 34.2ms**（<1s；D3 门限 <100ms；D1 catch_up 已被 bringup 吸收，未复现 ~0.4s 冷摊），形状 `{sid:{type}}` 成立（样本 `{"type":"idle"}`）。
- 核 `/session?limit=1`：200，25.92ms。
- 桥 `/healthz` ×3：全 200，p50 **4.31ms**，`kernelChannel=up`，accepted 35+。
- 桥 `/api/session/status` ×3：全 200（`{"data":[]}`），p50 23.27ms。
- 桥 `/api/session/active` ×3：全 200（`{session_ids:[],source:kernel,stale:false}`），p50 13.6ms。
- **无 504/502**（除下述测试参数 artifact）。
- **无孤儿**：旧 37500/27576/36964/16532/28664 全退；单核 17016、单桥 26520、单 guardian；端口 owner 正确。
- **稳定性抽样**：60s 窗 4 样，核/桥 pid 与端口 owner 恒定，全 up，无重启。
- **L-MSG 历史读取**（不注入模型）：核 `/session/{id}/message` 200（210KB）；桥 `/api/session/{id}/message`（无参 / `?cursor=0`）200（205KB）。
  - **注**：桥 `?limit=5` 触发 `502 BRIDGE_PROTOCOL_MISMATCH: next_cursor 非法`（桥分页协议用 `cursor` 而非 `limit`；测试参数 artifact，非部署缺陷）。
- **共享 DB**：`rm_session` = 1102（≈计划 1101，D1 catch_up 语境）。

## 5. 回退状态

- **未触发回退**（无单进程启动失败、无大面积异常，未还原任何 `.orig`，未反复强杀）。
- 驻留回退能力：DEPLOYMENT_PLAN §1/§5 的 `.orig` 与降级 env（`EUREKA_READMODEL_FULL_REBUILD=1` / `EUREKA_ROUTER_READMODEL=0` / `EUREKA_PROMPT_CACHE_MAX=0` / `EUREKA_SESSION_MESSAGES_HOT_MAX=0`）保持可用。

## 6. 残差 / 未完成

1. **30min 崩溃/重启循环**：仅做 60s 抽样（无循环）；30min 全窗未观测（受单轮时限约束），建议人类/主线程持续观察。
2. **forest dist UI**：仅按 mtime 判据确认加载新 dist；集群树渲染/`audit≤1000` 行为未点选确认。
3. **桥进程树归属**：桥 guardian 仍挂在 start_dev child(31912) 树下 → 未来 `start_dev --stop` 会再次连带停桥（既有形态，非本次引入）；下次停栈后需按 fallback 重建桥。
4. **桥 `?limit=` 分页参数**：返回 502（`cursor` 才合法）——既有参数契约，非本次部署引入，登记待查。
5. **完整复算**（1M/99k、真实模型回合、D-LR-1 直播、L-KM/L-MSG cap 行为）：未跑，归人类/主线程 live test。
6. **全局闭合**：未宣称；PACK-HR 打包冒烟/出包仍需人类裁决。
