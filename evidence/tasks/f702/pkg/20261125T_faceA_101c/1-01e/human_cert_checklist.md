# 1-01e · 人类需提供项 —— 3 行可执行清单

> 叶 F702 面-A · run=`20261125T_faceA_101c` · 2026-11-25
> 现状：`cert_ready_checks.ps1` 实跑 → `cert env ready = False; missing = [CHERRY_CERT_PATH,CHERRY_CERT_KEY,CHERRY_CERT_CSP]`，rc=3 `BLOCKED(cert_human_external)`。
> 纪律：证书=人类外部密钥，**不落仓、不打印、不入日志**。以下仅列「人类需提供/裁定」的项与形态，不含任何真实值。

---

## 三项（+1 授权口径）可执行清单

1. **C1 证书文件路径** → 设置 env `CHERRY_CERT_PATH` = 人类机器上证书文件**绝对路径**（.pfx/.p12 或证书文件）；仅注入 env，不落仓。
2. **C2 密钥容器名 + C3 CSP 名** → 设置 env `CHERRY_CERT_KEY` = 密钥容器名、`CHERRY_CERT_CSP` = CSP 名（如 `Microsoft Software Key Storage Provider`）；二者为字符串，非口令明文。
3. **C5 授权口径** → 人类裁定：①是否启用签名（`WIN_SIGN=1`）；②是否将 `verifyUpdateCodeSignature` 由 `false` 改 `true`（更新链校验；改动需重测 updater）。

> 可选 C4：`WIN_SIGN_TIMESTAMP_URLS`（逗号分隔；不填用默认 DigiCert/Sectigo/GlobalSign×2）。
> 提供后由 `scripts/win-sign.js`（既有，未改）在打包时签名；随后跑 `cert_ready_checks.ps1 -TargetDir <dist\win-unpacked>` 期望 **rc=0（全 Valid）**。
