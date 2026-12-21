# R9 RECOVERY_LOCK — module12

- 状态：**LOCKED**
- 建立：2026-10-27 03:47:50（本地）
- 范围：`modules/模块12_集群树可视化/**`（`src/`、`dist/`、`tests/`、构建/测试配置）
- 备份：`test_reports/f27/r9/recovery/module12_backup_20261027_034750/`
- 演练副本：`test_reports/f27/r9/recovery/drill_20261027_034750/`
- 清单：`test_reports/f27/r9/recovery/BACKUP_MANIFEST_20261027_034750.json`
- 复算脚本：`test_reports/f27/r9/recovery/b1_backup.py`

## 冻结基线

| 项 | 值 |
|---|---|
| 文件数（不含 node_modules） | 97 |
| 总字节 | 1,041,110 |
| `dist/index.js` 字节 | 474,121 |
| `dist/index.js` SHA-256 | `b95bc139eb45f212613ae83bf0482bcb07c40daa2ad3e62ad2de2a50c5e8732f` |
| source ↔ backup | 逐文件字节相等 ✅ |
| backup ↔ drill | 逐文件字节相等 ✅ |

## 锁定规则（R9 期间）

1. **禁止 `npm run build` / `vite build`**：`vite.config.ts` 的 `outDir=dist` + `d.ts` 会在 build 时自指覆盖唯一实现副本。
2. **恢复前禁止改 `src/domain/**`**：domain 仍是 shim，是运行期落到冻结 `dist/index.js` 的唯一机制；改 shim 会污染恢复基线。
3. **只有 REC 组可写 `src/domain/**`**；PROD 组只写 `src/view/**`；P-4 单写 cherry 宿主接线。
4. 任何 module12 写操作前先核对 `dist/index.js` 哈希仍等于上表；不等即停手并上报。
5. 解冻条件（全部满足）：REC 子集 16/18 恢复 + parity 对账 + 通道 A 绿 + `tsc` 不新增错误；解冻动作由 R9 lead 书面记录。
6. 全量 18/18、`clusterIsoLayout`、`tsc=0`、build 加固属**后置批**，不在 R9 解冻范围内。

## 复算

```powershell
$env:PYTHONIOENCODING="utf-8"
python "D:\eureka_agent\test_reports\f27\r9\recovery\b1_backup.py"  # 已存在备份会拒绝重跑
python -c "import hashlib,pathlib; p=pathlib.Path(r'D:\eureka_agent\modules\模块12_集群树可视化\dist\index.js'); print(hashlib.sha256(p.read_bytes()).hexdigest())"
```

## 声明

- 本锁不宣称 module12 已恢复；当前仍是 47 文件 / 15 domain shim / 6 tests 缺失状态。
- 本锁不替代 `git` 回滚；仓目前 0 commit。
