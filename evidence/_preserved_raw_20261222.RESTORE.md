# 还原 `evidence/_preserved_raw_20261222/`

原始证据（72,711 文件 / 3.36 GiB）以 xz 压缩分卷形式随仓保存；未压缩目录不纳入 git（见 `.gitignore`）。

- 分卷：`_preserved_raw_20261222.tar.xz.part-001` ~ `part-003`（每卷 ≤90MB，合计 223.2 MB）
- 校验：`_preserved_raw_20261222.PARTS.sha256`
- 归档内路径：`evidence/_preserved_raw_20261222/...`（在仓库根解压即还原到原位置）

## 校验分卷（可选）

- Linux / macOS：`cd evidence && sha256sum -c _preserved_raw_20261222.PARTS.sha256`
- Windows：`certutil -hashfile evidence\_preserved_raw_20261222.tar.xz.part-001 SHA256`（逐卷比对 `PARTS.sha256`）

## 还原

### Linux / macOS

```bash
cat evidence/_preserved_raw_20261222.tar.xz.part-* | tar -xJ
```

### Windows (cmd)

```bat
copy /b evidence\_preserved_raw_20261222.tar.xz.part-001+evidence\_preserved_raw_20261222.tar.xz.part-002+evidence\_preserved_raw_20261222.tar.xz.part-003 evidence\_preserved_raw_20261222.tar.xz
tar -xJf evidence\_preserved_raw_20261222.tar.xz
del evidence\_preserved_raw_20261222.tar.xz
```

### PowerShell

```powershell
$parts = Get-ChildItem evidence\_preserved_raw_20261222.tar.xz.part-*
$out = [System.IO.File]::Create("$PWD\evidence\_preserved_raw_20261222.tar.xz")
foreach ($p in $parts) { $b = [System.IO.File]::ReadAllBytes($p.FullName); $out.Write($b,0,$b.Length) }
$out.Close()
tar -xJf evidence\_preserved_raw_20261222.tar.xz
Remove-Item evidence\_preserved_raw_20261222.tar.xz
```

> 若系统自带 `tar` 不支持 xz，可用 7-Zip 解压合并后的 `.tar.xz`（先按上面方式合并分卷）。

还原后目录：`evidence/_preserved_raw_20261222/`（含 `MANIFEST.md`；与压缩前逐文件一致）。
