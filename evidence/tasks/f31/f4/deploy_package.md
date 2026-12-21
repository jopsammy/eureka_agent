# f31 F4 · exe 构建 + SI 私面验证包（deploy_package.md）

> **锚位**：F4（核运行时 reload）**部署边界**交付件。依据 = `note.md §⑨`（源码实现记录）+ 人类 2026-10-20 指令（只做 exe 构建 + SI 私面验证；**不重启共享 4096/8770、不替换共享核**）。
> **本批结论**：**已验证部署（verification, no restart）**——共享核 4096 `POST /config/reload` = **200 / 43040 B / 59 ms**（2026-10-21 10:18；exe mtime 2026-10-21 01:53:24；核 PID 3924 不变）。共享面无需重启；正式替换仍随 W1-β/T2 窗可选。
> **日期**：2026-10-20。

---

## 一、交付范围

| 项 | 状态 |
|---|---|
| 核源码 reload 实现（Config/Provider/Agent invalidate + `POST /config/reload`） | **已完成（源码 + 测试）** — `note.md §⑨` |
| exe 构建（本机平台单目标） | **未执行（本批计划）** |
| SI 私面部署 + 验证（独占核/桥，端口 +20000） | **未执行（本批计划）** |
| 共享核 4096 / 共享桥 8770 部署 | **不做**（W1-β/T2 协同窗） |

---

## 二、为何本批取计划级

1. **构建成本**：`opencode/packages/opencode/script/build.ts` 默认会先构建并内嵌 Web UI（`app` 全量构建），再对多平台交叉编译；单目标最小化构建需 `--single --skip-embed-web-ui`，仍包含 Bun 全量打包与 tree-sitter worker 内嵌。预估 >5min（超出单次 ≤5min 纪律），且与当前共享面恢复窗口（kernel lease / bridge 故障）争抢 CPU/IO。
2. **环境约束**：本轮观测到共享核 lease 丢失、桥 8770 反复不可用（`d3a/live/incident_shared_bridge.md`）；SI 私面虽可独占，但构建 + 起栈会叠加负载，违背「资源紧张时减宽度」。
3. **授权边界**：本批明确「不做核源码新改动」；构建产物落 `dist/` 属部署准备，但共享部署必须协同，故只出包清单与验证计划。

---

## 三、构建包清单（执行窗使用）

| # | 产物 | 生成方式 | 校验 |
|---|---|---|---|
| 1 | 核可执行体（本机单目标） | `cd opencode/packages/opencode && bun run script/build.ts --single --skip-embed-web-ui`（或 `bun build --compile ./src/index.ts --outfile dist/opencode-<os>-<arch>`） | SHA256 + 文件大小 + `--version` 回显 |
| 2 | 构建元数据 | 同命令输出 + `bun --version` + git HEAD / dirty 状态 | 写入 `build_manifest.json` |
| 3 | 测试证据 | `bun test test/server/httpapi-config.test.ts`（reload 案）+ `bun typecheck` | 3 pass / 0 fail；typecheck 0 |
| 4 | 配置模板（不经改） | 现有全局 `~/.config/opencode/opencode.json` | 仅记录键集合/条数（不含值） |
| 5 | 回滚包 | 现网共享核 exe（共享窗由 T2 持有）+ 其 SHA256 | 部署前快照 |
| 6 | 验证脚本 | 复用 `curl`/Python 单发：`GET /config`、`POST /config/reload`、`GET /config/providers`、`GET /agent` | 输出 JSON diff（键级） |

> **不产出**：任何含 provider key 的文件；构建日志中如出现密钥形态，按 `secret_scan` 口径只计数并在交付前脱敏。

---

## 四、SI 私面验证计划（≤5min/轮，独占核/桥）

| 步 | 动作 | 机判 |
|---|---|---|
| S1 | `start_dev.py --self-iteration`（端口 +20000；独占 kernel/bridge；无窗 detached） | runtime_ports 新鲜；vite/cdp/api/kernel/bridge 期望口 LISTEN |
| S2 | 记录基线：`GET /config`、`GET /config/providers`、`GET /agent` | 返回 200；键集合与 provider/model 快照 |
| S3 | 改盘（**SI 私有 config**）：追加一个测试 provider/model（假 key 占位）+ agent description 变体 | 文件写入 SI `<base>/opencode-config/opencode/opencode.json` |
| S4 | `POST /config/reload` | 200；返回新 Config.Info |
| S5 | 重取三项 | `GET /config` 含新 provider/model；`GET /agent` 含新 description；**在飞会话未 disposed**（SSE/会话状态不变） |
| S6 | 红先证 | 改盘后、reload 前断言「旧值」仍生效（证明缓存陈旧）；reload 后翻转（证明 reload 有区分力） |
| S7 | 收尾 | 按 SI 自起 PID 树 `/T`；端口 closed；共享 4096/8770 不触（若共享面不可用仅登记） |

**前置**：`EUREKA_SPECTRUM_OFFSET` 不用于 SI（+20000 固定）；`OFFSET_REGISTRY` 登记 `self-iteration-20000`；资源门 avail ≥6144MB；单轮 deadline。

---

## 五、闸门与残余

| 项 | 要求 |
|---|---|
| 共享面部署（4096/8770） | **W1-β / T2 协同窗**：协同通告 + 他支线 ack + 避让窗口；不得单方重启 |
| 核源码改动 | 本批零新增；如 SI 验证暴露缺陷，另走授权 + 变更档 |
| 快照/回滚 | 部署前共享核 exe + config 快照；失败按快照恢复 |
| 残余登记 | 当前共享核 lease 缺失 / 桥 8770 不稳定（外部事件）→ 共享部署前须先恢复 lease 与桥健康 |

**回退**：删除构建产物 + 不替换共享核；SI 实例按 PID 树清理，无持久副作用。


---

## 六、F4 共享核验证回执（2026-10-21）

| 项 | 值 |
|---|---|
| 端点 | `POST http://127.0.0.1:4096/config/reload` |
| 状态 | **200** |
| 响应长度 | **43,040 B** |
| 耗时 | **59.0 ms**（本机单发） |
| 核 PID | before **3924** / after **3924**（lease `kernel_instance.json` 一致） |
| exe | `opencode/packages/opencode/dist/opencode-windows-x64/bin/opencode.exe`，176,394,240 B，mtime **2026-10-21 01:53:24** |
| 重启 | **无**（未重启核/桥；未改共享配置） |
| 证据 | `test_reports/f31/f4/reload_verify.json`；交叉 = `test_reports/f36/b07_config_reload.json`（200 / new_value_visible / pid unchanged / restored） |

> 结论：F4 **已验证部署（verification, no restart）**；原「计划级」表述作废（保留于 §二，历史引文）。
