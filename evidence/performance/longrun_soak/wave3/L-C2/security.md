# L-C2 安全风险清单（脱敏）

- 断面：2026-12-05
- 性质：只读审计。**不打印任何 key/secret 值**，不做攻击性利用。
- 结论：**未发现可远程利用的鉴权缺失 / 路径穿越 / secret 泄漏**；仅本地暴露面低危注记。

## 1. 本地回环 provider 鉴权

| 面 | file:line | 现状 | 等级 | 备注 |
|---|---|---|---|---|
| 本地降级模型 server | `cherry-studio-v1.9/src/main/services/EurekaLocalModelService.ts:189-190,275,510` | `llama-server --host 127.0.0.1`；端口在 127.0.0.1:0 分配；base_url=`http://127.0.0.1:<port>/v1` | **低** | 回环 + 临时端口；server 本身无 auth，暴露面限本机进程（本地模型 server 常规形态）。无 0.0.0.0 绑定。 |
| 真值面写网关 | `modules/模块i_EurekaProkaryon/event/gateway.py:82-84,206-211` | 127.0.0.1 + `x-prokaryon-write-token`；无 token 拒绝启动（fail-closed 401 `EUREKA_WRITE_TOKEN_INVALID`） | **低（受控）** | 写通道强制 token；建议保持。 |
| 核 session server | `modules/模块i_EurekaProkaryon/session/server.py:121` | WriteGateway 127.0.0.1 临时端口 + token | **低（受控）** | — |

- 未发现监听 `0.0.0.0` 的 eureka 自有 provider/网关面（扫描 `--host|0.0.0.0` 仅命中 `f34_eureka_guard.py` 的探测，非绑定）。

## 2. 路径穿越（会话 id / path 拼接）

| 面 | file:line | 现状 | 等级 |
|---|---|---|---|
| undo/recovery 路由 | `modules/模块0_核适配层/u0_gb2_endpoints.py:305-306` `ursl_bridge_path = f"/api/session/{session_id}/{action}"` | 会话 id 进入的是 **URL 路径**，交 in-process router 分发；**非文件系统路径** | **低**（URL 路由歧义，非 FS 穿越） |
| FS 读链 | 全 `modules/**/*.py` 扫描 `os.path.join(..., session_id)` | **无命中**；truth DB `db_path` 固定/按实例派生，会话 id 为 DB 行键 | 无 |
| IDE 面板读文件 | `cherry-studio-v1.9/src/main/services/idepanel/idePanelIpc.ts:511 fsReadFile(path)` 等 | 按设计读取用户请求的工作区文件（本地 IDE 语义；非远程面） | **低（by design）** |

- 未发现会话 id/path 以未校验形式拼接成文件系统读取路径。

## 3. 日志 / 异常泄漏 secret

| 面 | file:line | 现状 | 等级 |
|---|---|---|---|
| 供应商目录配置 | `modules/模块0_核适配层/u0_provider_catalog.py:162-177` | 只接受 **env 名**（`api_key_env`），绝不以密钥值当 env 名；异常**不回显 key 原值** | 无（防守到位） |
| 全量日志扫描 | `modules/**/*.py`（log/print/logger + key/secret/password/authorization/bearer/token） | 命中均为错误码/错误消息/令牌**文件写入**；**无 secret 值落日志** | 无 |
| 令牌落盘 | `modules/模块0_核适配层/u0_mode_control.py:192` | `tmp.write_text(token)`（写文件，非日志） | 注记（令牌文件权限未审计，超本叶范围） |

## 4. 综合结论

- 鉴权：写通道 token fail-closed；本地模型回环+临时端口，无可远程利用缺口。
- 穿越：会话 id 仅入 URL 路由，不入 FS 路径。
- secret：无明文泄漏路径；供应商密钥仅以 env 名引用。
- **未输出任何 key/secret 明文**（本档与全部日志均脱敏）。
