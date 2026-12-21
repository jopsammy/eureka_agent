# 1-01e · 签名证书 —— 证书到位后一键校验（骨架 + 前置清单）

> 叶 F702 面-A · run=`20261124T_faceA_build01`
> 状态：人类 2026-11-24 裁「签名证书稍后提供」⇒ 本子点维持 **`BLOCKED(cert_human_external)`**；本轮只准备「证书到位后一键校验」脚本 + 清单 + 盘点基线。**不自签、不打印/落盘证书口令。**

---

## 一、脚本（本轮已产出并实测可运行）

`1-01e/cert_ready_checks.ps1`
- 能力：①校验证书 env 是否就位（只判存在性，**不打印值**）；②递归盘点 `.exe/.dll/.node` 的 `Get-AuthenticodeSignature`（Status/Signer/TimeStamper）；③判定并退出码：`0`=全 Valid(PASS) / `2`=存在非 Valid(FAIL) / `3`=证书 env 未就位(BLOCKED)。
- 用法：
  ```powershell
  # 无证书阶段：仅出基线盘点（不进 BLOCKED 分支）
  powershell -ExecutionPolicy Bypass -File cert_ready_checks.ps1 `
      -TargetDir "D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked" `
      -InventoryOnly -ReportPath "<run>\evidence\cert_ready_inventory.txt"

  # 证书到位 + 重新打包后：正式校验（要求 env 就位）
  powershell -ExecutionPolicy Bypass -File cert_ready_checks.ps1 `
      -TargetDir "D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked" `
      -ReportPath "<run>\evidence\cert_ready_inventory_after_sign.txt"
  ```
- **本轮实测**（`-InventoryOnly`，产物 = 本轮 Run#3 的 win-unpacked）：
  - `total binaries = 81`；`NotSigned = 19`；`UnknownError = 56`；`Valid = 6`；rc=2。
  - 基线落盘：`evidence/cert_ready_inventory.txt`（逐文件）+ `evidence/unsigned_inventory_baseline.txt`（同源副本）+ `evidence/cert_ready_inventory.stdout.txt`（脚本 stdout）。
  - 解读：`Valid=6` = Microsoft 预签第三方件（conpty.dll / OpenConsole.exe / d3dcompiler_47.dll / dxil.dll）；**本工程产物（`Eureka Agent.exe`、`app.asar` 内原生件、`rtk.exe`、`rg.exe`）均 NotSigned/UnknownError** = 本轮未签名（`WIN_SIGN` 未置，win-sign.js no-op）——如实基线。

---

## 二、前置清单（证书到位前人类需提供 / 授权）

| # | 项 | 形态 | 落点（不落仓） | 现状 |
|---|---|---|---|---|
| C1 | 代码签名证书文件 | 绝对路径（.pfx/.p12/证书文件） | env `CHERRY_CERT_PATH` | **未提供**（BLOCKED） |
| C2 | 密钥容器名 | 字符串（CSP key container，非口令明文） | env `CHERRY_CERT_KEY` | **未提供** |
| C3 | CSP 名 | 字符串 | env `CHERRY_CERT_CSP` | **未提供** |
| C4 | （可选）时间戳 URLs | 逗号列表 | env `WIN_SIGN_TIMESTAMP_URLS` | 有默认 4 个（DigiCert/Sectigo/GlobalSign×2） |
| C5 | 签名授权 [V] + 是否改 `verifyUpdateCodeSignature`(false→true) | 人类裁决 | 面-A 人裁点 | **待裁** |

> 环境事实（本轮实测）：`CHERRY_CERT_PATH/KEY/CSP` 三者 **均未置** → `cert env ready = False`。

---

## 三、无签名二进制盘点命令（门后核验「无未签名二进制」）

```powershell
# 方法 A（脚本，推荐）：见 §一，rc=2 即有非 Valid
# 方法 B（一行版）
$root = (Resolve-Path "dist\win-unpacked").Path + "\"
Get-ChildItem -LiteralPath ($root.TrimEnd('\')) -Recurse -File |
  Where-Object { $_.Extension -in '.exe','.dll','.node' } |
  ForEach-Object {
    $s = Get-AuthenticodeSignature -LiteralPath $_.FullName
    [pscustomobject]@{ Status = [string]$s.Status; Rel = $_.FullName.Substring($root.Length) }
  } | Group-Object Status | ForEach-Object { "STATUS $($_.Name) = $($_.Count)" }
```

**判据（预注册）**：
- 证书到位 + 重新打包后，`cert_ready_checks.ps1`（非 InventoryOnly）应 **rc=0，全部 Valid**；
- 允许白名单：Microsoft 预签第三方件本就 Valid（conpty/OpenConsole/d3dcompiler/dxil）——不要求重签，但不得被误判为未签名；
- 红先证：先在未签名产物上跑（应 rc=2，列 75 非 Valid）→ 红；签名后跑（应 rc=0）→ 绿。**本轮只取得红侧基线，绿侧待证书。**

---

## 四、签名流程（证书到位后，沿用现有 `scripts/win-sign.js`，不改）

1. 注入 env（C1–C3，及可选 C4）+ `WIN_SIGN=1`（不落仓、不打印）；
2. 重新打包（如 `electron-builder --win --x64`，或对产物触发签名）→ 触发 `win.signtoolOptions.sign=scripts/win-sign.js`；
3. 跑 `cert_ready_checks.ps1`（非 InventoryOnly）→ 期望 rc=0；
4. `verifyUpdateCodeSignature` 是否改 true = 独立裁决（C5），不在 1-01e 默认动作内。

> 失败模式见前轮 `1-01e/signing-skeleton.md §四`（S1–S6）仍适用。

---

## 五、三值

- **1-01e = `BLOCKED(cert_human_external)`**（维持）
  - 已达成（真实）：证书到位后一键校验脚本（**已实测运行**，出 unsigned 基线 81 件 / NotSigned19 / UnknownError56 / Valid6）+ 前置清单 C1–C5 + 无签名盘点命令 + 判据 + 签名流程。
  - 阻塞：证书 C1–C3 未提供、C5 待裁 → 真实签名与 `rc=0(全 Valid)` 绿侧无法执行。
  - **不宣称签名验证通过**。
