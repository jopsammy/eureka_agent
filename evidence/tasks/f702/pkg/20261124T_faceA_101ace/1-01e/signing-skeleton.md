# 1-01e · 签名证书 —— 骨架 + 前置清单（证书 = 人类外部密钥）

> **子点**：1-01e（PKG 打包分发 8 子点之一，门前可做项）
> **归属**：F702 面-A 门与预置面 · 叶（1-01 门前子点 = a/c/e + 骨架）
> **写面**：只读审计 + 骨架文档；**证书不落仓、不打印、不入日志**；**未改任何源文件**
> **三值**：见 §五（当前 = `未闭合`/`BLOCKED`，见下）
> **人裁点**：签名证书授权 = 人类（face-spec §六「签名证书授权（1-01e，证书=人类外部密钥）——人类」）

---

## 一、现状：现有签名机制（只读证据）

### 1.1 配置位置

`cherry-studio-v1.9/electron-builder.yml`:

```yaml
win:
  signtoolOptions:
    sign: scripts/win-sign.js
  verifyUpdateCodeSignature: false
```

`cherry-studio-v1.9/scripts/win-sign.js`（签名钩子）：

| 事实 | 值 |
|---|---|
| 开关 | `process.env.WIN_SIGN`（仅当置真时签名，否则跳过） |
| 证书路径 | `process.env.CHERRY_CERT_PATH` |
| 密钥容器 | `process.env.CHERRY_CERT_KEY`（对应 signtool `/k`） |
| CSP | `process.env.CHERRY_CERT_CSP`（对应 signtool `/csp`） |
| 签名命令 | `signtool sign /tr <tsUrl> /td sha256 /fd sha256 /v /f "<CERT_PATH>" /csp "<CSP>" /k "<KEY>" "<file>"` |
| 时间戳源 | `WIN_SIGN_TIMESTAMP_URLS`（逗号分隔）或默认 DigiCert/Sectigo/GlobalSign×2 |
| 重试 | 每时间戳最多 3 次，间隔 5s/10s；全失败抛错 |
| 缺 env | 抛 `CHERRY_CERT_PATH, CHERRY_CERT_KEY or CHERRY_CERT_CSP is not set` |

> **语义判定**：当前走 **Windows 证书存储 / CSP key container 签名**（`/f` 证书文件 + `/csp` + `/k` 容器），**不是**纯 PFX+口令；即证书=人类机器上的外部密钥材料（文件 + 密钥容器 + CSP 名），全在 env 注入，仓内零残留。与「证书不落仓」红线一致。

### 1.2 `verifyUpdateCodeSignature: false` 说明

- 更新链（electron-updater）**不校验**更新包签名 → 发行安全留白。
- 1-01e 范围：**签名生成 + Authenticode 校验 + 无签名二进制盘点**；是否改 `verifyUpdateCodeSignature` = 发行安全取舍，属门批/4-02，**本叶不擅自改**，登记为前置待决项。

### 1.3 现存公证钩子

`afterSign: scripts/notarize.js`（macOS notarize；`mac.notarize: false`）。对 Windows 无影响，仅登记。

---

## 二、签名骨架（门前可做，非产品码）

### 2.1 目标（门后 / 4-02 承接）

1. 安装包（NSIS setup.exe）、portable.exe、主 exe（`Eureka Agent.exe`）、以及**所有随包原生二进制**（`.node` / `rtk.exe` / 冻结桥 exe）**全部**由受信证书签名；
2. Authenticode 链有效、时间戳有效；
3. 无未签名二进制（盘点法见 §三）。

### 2.2 骨架步骤（dry-run 口径，不在此执行）

```
① 人类注入 env（外部密钥，不进仓/日志）：
   WIN_SIGN=1
   CHERRY_CERT_PATH=<人类持证书文件绝对路径>
   CHERRY_CERT_KEY=<密钥容器名>
   CHERRY_CERT_CSP=<CSP 名>
   WIN_SIGN_TIMESTAMP_URLS=<可选覆盖>
② electron-builder --win --x64   （触发 win.signtoolOptions.sign=scripts/win-sign.js）
③ 对每个产物执行 Authenticode 校验（§三）
④ 对随包二进制盘点未签名项（§三）
```

> **不打印密钥**：本叶骨架**只描述 env 名与命令形状**，不含任何真实证书路径/口令/容器名。

---

## 三、前置清单 + 校验命令（可机判）

### 3.1 需人类提供的东西（闸门包 · 证书类）

| # | 需人类提供 | 形态 | 落点 | 说明 |
|---|---|---|---|---|
| C1 | 代码签名证书文件 | 绝对路径（`.pfx`/`.p12` 或证书文件） | env `CHERRY_CERT_PATH` | **不落仓**；仅人类机器持有 |
| C2 | 密钥容器名 | 字符串 | env `CHERRY_CERT_KEY` | CSP key container（非口令明文） |
| C3 | CSP 名 | 字符串 | env `CHERRY_CERT_CSP` | 如 `Microsoft Software Key Storage Provider` |
| C4 | （可选）时间戳 URLs | 逗号列表 | env `WIN_SIGN_TIMESTAMP_URLS` | 默认已有 4 个 |
| C5 | 签名授权（[V]） | 人类裁决 | face-spec §六 | 是否启用 `WIN_SIGN` + 是否改 `verifyUpdateCodeSignature` |

### 3.2 Authenticode 校验命令（门后对产物执行）

```powershell
# 单文件签名有效性 + 证书链 + 时间戳
Get-AuthenticodeSignature "D:\...\Eureka-Agent-<ver>-x64-setup.exe" | Format-List Status, StatusMessage, SignerCertificate, TimeStamperCertificate

# 期望：Status = Valid；SignerCertificate 主体=签发对象；TimeStamperCertificate 非空
```

```powershell
# 批量：递归校验某目录下 .exe/.dll/.node 签名状态
Get-ChildItem -Path "<install_or_dist_dir>" -Recurse -Include *.exe,*.dll,*.node |
  ForEach-Object { $s = Get-AuthenticodeSignature $_.FullName; [pscustomobject]@{ File=$_.FullName; Status=$s.Status } } |
  Format-Table -AutoSize
```

### 3.3 无签名二进制盘点方法（门后可机判）

> 目标：证明「无未签名二进制」（electron-builder / 冻结桥 / 原生件都可能漏签）。

**方法 A —— 按签名状态过滤（推荐）**

```powershell
$bad = Get-ChildItem -Path "<dir>" -Recurse -Include *.exe,*.dll,*.node |
  Where-Object { (Get-AuthenticodeSignature $_.FullName).Status -ne 'Valid' }
$bad | Select-Object FullName | Format-Table -AutoSize
# PASS 判据：$bad.Count -eq 0
```

**方法 B —— 从 asarUnpack + extraResources 推导「必须有签名」集合，逐一断言**
- asarUnpack 列（electron-builder.yml:72-86）：`out/proxy/**`、`resources/**`、`*.{metal,exp,lib}`、sharp、claude-agent-sdk、ripgrep vendor、@parcel/watcher*、node-pty；
- extraResources：`watcher-host/`、`opencode-tool/`、**〔门后补〕`bridge-host/` 冻结桥 exe**；
- resources/binaries：`win32-x64/rtk.exe`；
- 期望集合 = 上列中所有 `.exe/.dll/.node`，逐一 `Get-AuthenticodeSignature` 断言 `Valid`。

> 红先证（门后）：先在「未签名产物」上跑盘点脚本 → 能列出未签名项（红）；再在「已签名产物」上跑 → 空（绿）。本页只给方法，**不宣称已跑**。

---

## 四、失败模式

| ID | 失败 | 检测 |
|---|---|---|
| S1 | `WIN_SIGN` 未置 → 静默不签名（无报错） | 产物 `Get-AuthenticodeSignature.Status = NotSigned` |
| S2 | env 三者缺一 → 抛错中断打包 | 构建日志 `CHERRY_CERT_* is not set` |
| S3 | 时间戳服务器不可达 → 重试耗尽抛错 | 签名日志 timestamp attempts |
| S4 | 原生件（.node/rtk/桥 exe）漏签 | §3.3 盘点 |
| S5 | 证书已过期/链不受信 | `Status = UnknownError/NotTrusted` |
| S6 | exe 名含空格致路径处理异常 | 产物名 `Eureka Agent.exe` → 签名命令引号 |

---

## 五、三值结论

- **1-01e = `未闭合`**（且含 `BLOCKED` 子态）
  - 已达成（真实）：现有签名机制审计（env 名 / signtool 命令 / 时间戳 / 重试）+ `verifyUpdateCodeSignature=false` 登记 + 签名骨架步骤 + 前置清单（C1–C5）+ Authenticode 校验命令 + 无签名二进制盘点两法 + 6 条失败模式。
  - **`BLOCKED(cert_human_external)`**：真实签名与 Authenticode 校验**无法在无证书环境下执行**——证书=人类外部密钥，本叶不持有、不落仓。**签名产物生成 + `Status=Valid` 校验** 均待人类提供 C1–C5。
  - **不得**把「写了签名方案」写成「签名已验证通过」；本子点**不宣称闭合**。

## 六、未闭合项（交回 leader / 人类）

1. 人类提供 C1–C5（证书路径 / 密钥容器 / CSP / 时间戳 / 签名授权 [V]）→ 真实签名解锁。
2. `verifyUpdateCodeSignature` 是否由 `false` 改 `true`（更新链校验）= 发行安全取舍，待门批/4-02 裁决（本叶不擅改）。
3. 真实 Authenticode 校验（Status=Valid）+ 无签名二进制盘点 = 需证书 + 已签名产物（门后）。
4. 冻结桥 exe（1-01c 产物）若为 exe 形态，须纳入签名集合（与 1-01c 联动）。
