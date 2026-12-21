# cui.native — Python/Rust 热路径

## 当前状态（2026-11-04 实测）

- **纯 Python fallback = 默认路径，可用且完整**（扩展缺失时自动使用）。
- **Rust/PyO3 扩展 = 已构建、已实测**（本机 CPython 3.13.5 / Windows x64）：
  - 工具链：`rustc 1.99.1` / `cargo 1.99.1`（`x86_64-pc-windows-msvc`）/ `maturin 1.16.0`。
  - 构建：`python -m maturin build --release --out dist`，clean 全量编译 **13.21s**。
  - wheel：`dist/cui_native-1.0.0-cp313-cp313-win_amd64.whl`。
  - 扩展文件：`_cui_native.cp313-win_amd64.pyd`（从 wheel 解出后放在本目录，供包内相对导入）。
  - 对拍：10 个热路径函数各 **1200 组随机输入**，native == fallback == reference（逐字节）；fuzz **1200 次**随机字节。全部通过。
  - 证据：`evidence/cui/native/{build,equivalence,fuzz,packaging}.json`。
- 注意：`maturin` 报告扩展依赖 CPython 环境自带的 `zlib.dll`（本机 `D:\miniconda3\zlib.dll`）；在构建它的同一 Python 解释器下导入正常。跨解释器分发需另行打包该 DLL。

`native_version()`：扩展 `cui.native/1.0.0`；fallback `cui.native/1.0.0+fallback`。

## 选择规则（`cui/native/__init__.py`）

| `CUI_NATIVE` | 行为 |
|---|---|
| 缺省（未设置）/ `off` / `0` / `false` / `no` | 纯 Python fallback（默认，向后兼容） |
| `require` | 必须导入 `_cui_native`；缺失 → `CUI-E-906` |
| `1` / `true` / `on` / `auto` / `native` | 能导入扩展则用扩展；否则 fallback |

native 为**显式启用**：构建扩展后需设置 `CUI_NATIVE=1`（或 `auto`）才会走到 Rust 路径；
不设置时仍是原来的纯 Python fallback，既有测试不受影响。
选择是**逐函数**的：扩展存在但缺少某个导出时，该函数回退到 Python。

## 导出面（10 个热路径函数 + 1 个元函数）

```
sha256_hex(data) -> str
content_oid(data) -> str                 # "sha256:" + sha256(raw)
object_oid(stored) -> str                # "sha256:" + sha256(stored)
h_leaf(path_utf8, entry_cbor) -> bytes
h_internal(depth, bitmap, children, subtree_count, subtree_bytes) -> bytes
h_shard(shard_key, shard_root_hash, entry_count, subtree_bytes,
        shard_struct_version=1) -> bytes
h_shardnode(level, left, right) -> bytes
h_root(root_struct_version, shard_tree_format_version, serialization_version,
       shard_scheme_version, hash_alg_id, shard_count, total_entry_count,
       total_bytes, shard_merkle_root) -> bytes
batch_content_oid(items) -> list[str]
canonical_node_bytes(node) -> bytes      # canonical CBOR (cui.cbor)
native_version() -> str                  # "cui.native/1.0.0[+fallback]"
```

## 字节口径（`_contract §16.7` / `12 §5.6`）

- **逐字节相等**：`content_oid`、canonical node bytes、`global_root_hash`（`h_root`）、
  `h_leaf` / `h_internal` / `h_shard` / `h_shardnode`（proof/shard 预映像）、
  `sha256_hex`、`batch_content_oid`。
- **仅 `codec="raw"` 跨实现可比**：`object_oid`（zstd 压缩流不承诺逐字节一致）；
  测试只对 raw 存储字节断言相等，不无条件对拍跨 codec。
- `canonical_node_bytes` 对 `bytes` / `bytearray` / `memoryview` 原样返回，
  其余值复用 Python 的 `cui.cbor.dumps`，与 fallback 完全一致。
- fallback 不 import `cui.root.hashes`，以便等价测试真正比较两条路径。

## 构建与安装（本机实测）

```powershell
cd D:\eureka_agent\modules\模块14_崔判官系统\cui\native
cargo fetch
python -m maturin build --release --out dist
python - <<'PY'
import glob, os, zipfile
wheel = sorted(glob.glob("dist/*.whl"))[-1]
with zipfile.ZipFile(wheel) as z:
    name = next(n for n in z.namelist() if n.endswith(".pyd"))
    with open("_cui_native.cp313-win_amd64.pyd", "wb") as fh:
        fh.write(z.read(name))
print(name)
PY
```

测试：

```powershell
cd D:\eureka_agent\modules\模块14_崔判官系统
$env:CUI_NATIVE="1"
$env:CUI_NATIVE_EVIDENCE_DIR="$PWD\evidence\cui\native"
python tests\test_cui_native_built.py
```

无扩展时测试自动 `skip` 并标记 `[未实测]`，不会伪造成 PASS。
