# LEAF-F 报告：`_pack_chain_depth` O(chain) → O(1)（WP-09 回归修复）

> 角色：GL-C / WP-09 pack 深度 O(1) 修复叶（Leaf-F）。仅做 `tree.py` 修复 + 正确性/回归冒烟；
> **不做全 benchmark、不做独立核验、不判 PASS/FAIL、不宣称闭合**。下文均为可复算的测量事实。

## 1. 改动（file:line）

改动文件：`D:\eureka_agent\modules\模块14_崔判官系统\cui\root\tree.py`（唯一代码改动；`nodes.py` 未改）

| 位置 | 内容 |
|---|---|
| `tree.py:159-160` | `_DEFAULT_PACK_DEPTH_CACHE_CAPACITY = 8192`；`_LEGACY_PACK_DEPTH_CACHE_VALUES = {"0","legacy","false","off","no"}` |
| `tree.py:163-180` | `_pack_depth_cache_enabled()`：读 `CUI_TREE_PACK_DEPTH_CACHE`，默认 on；`0/legacy/false/off/no` = 关（旧 O(chain)，且不读写 memo） |
| `tree.py:316` | `RootTree.__init__` 新增 `self._pack_depths: OrderedDict[str,int]`（per-instance，hex→depth，LRU 上限 8192） |
| `tree.py:501-510` | `_remember_pack_depth()`：写入 + `move_to_end` + 超限 `popitem(last=False)`（LRU 清理）；关闭态直接 return |
| `tree.py:512-555` | `_pack_chain_depth()` 重写：先查 memo（命中即 O(1) 返回）；未命中冷走一次，**回填链上每个 pack 的 depth**；链条中途遇 memo 命中即短路（depth += cached，break）；关闭态 = 旧逻辑（无 memo 读写） |
| `tree.py:486-499` | `_write_pack()`：`pack_oid` 计算后，`prev_depth = _pack_chain_depth(prev_pack) if prev_pack else 0`（prev 通常已缓存→O(1)），写入 `depth = prev_depth + 1` |
| `tree.py:594-605` | `_rebuild_pack()`（compaction、prev-less）：新包 `depth = 1` |
| `tree.py:693-725` | `_load_pack()`：先递归加载 prev（递归各层自行记 depth），随后 `depth = depth(prev)+1`；prev-less 包 `depth=1`；仅当缓存启用且未记录时写入（`_load_pack_into_view` 等 GC 路径留下的“已加载但无 depth”由首次探针冷走补齐） |

编码面**零改动**：`_encode_pack_bytes` 未动，pack payload 字节、`RootNode` 字段（`nodes.py`）与 root hash 计算均未动。

## 2. O(1) 机制（缓存填充点）

- 写路径：`_write_pack`（普通 append）、`_rebuild_pack`（compaction 后=1）在 pack 落 CAS 后立即登记 depth。
- 读路径：`_load_pack` 递归自尾向头逐层登记（restart / 打开 root 时一次填满整条链）。
- 兜底：任何未知 head 由 `_pack_chain_depth` 冷走一次并回填整链；此后每个 checkpoint 只做一次 dict 命中。
- 容量：8192，LRU 淘汰最旧（超出即丢，不影响正确性，只会多一次冷走）。

## 3. 深度正确性（on/off/参考三方逐值相等）

冒烟脚本：`test_reports\f37\drift\anchor-discovery\impl\wp08\pack_depth\fix\LEAF_F_SMOKE.py`
结果：`...\fix\LEAF_F_SMOKE_RESULT.json`（9/9 case `ok=true`；本叶只报测量事实）。

**3.1 链增长（max_chain=8，12 次 apply）**：head depth 序列
`2,3,4,5,6,7,8,1,2,3,4,5`（第 8 次 apply 触发 compaction → 1；build 后=1；全程 ≤8）。
每一步同时校验三源相等：memo 值 == 独立参考走链（直接读 CAS + `cbor.loads`，不经 tree memo）== 同实例 `CUI_TREE_PACK_DEPTH_CACHE=0` 冷走值；关闭态前后 memo 内容不变（证明关闭态不读写 memo）。

**3.2 restart（新 `RootTree` 打开同一根，chain=7）**：打开前 memo 为空；`entries(root)` 触发 `_load_pack` 递归后 memo 链上每包 depth 与参考一致；head depth=7。缓存 off 的新实例读取同为 7 且 memo 保持空。

**3.3 compaction**：`compact_packs` 报 `chain_before=7`、`chain_after=1`，新包 memo=1，参考走链=1；compaction 后新实例再读仍为 1；`entries` 前后相等、`verify.ok=true`、`root_hash` 不变（compaction 只改 pack 链，不改内容身份）。

**3.4 旧 v4 根 / 跨缓存读取**：整条链在 `CUI_TREE_PACK_DEPTH_CACHE=0` 下写出（writer memo 为空），随后 cache-on 的新实例读取：head depth=6，链上 6 个 pack 的 depth 全部与参考一致，`entries`/`verify` 正常。

**3.5 v3 fallback（`CUI_TREE_NODE_PACK=0`）**：`pack_chain_depth(None)=0`；未知 oid 保持旧语义（=1，不抛）；v4→v3 apply 后新根无 `node_pack_oids`，`entries`=3、`verify.ok=true`、可继续 v3 apply；旧 v4 head 的 memo depth 仍正确。

**3.6 O(1) 器械证据**（chain=6，拦截 `_get_node_bytes` 计数）：
- cache on：200 次 `pack_chain_depth(head)` → **0 次 pack 读**，合计 0.00038s；
- cache off（同实例）：200 次 → **1200 次 pack 读**（=200×6），合计 0.05962s。
即：缓存把每次 checkpoint 的整链遍历（每包一次 `cbor.loads`）降为一次 dict 命中。

## 4. root / verify / 编码未变证据

- **双跑等价**：同一 build+6 apply 序列分别在 cache on / cache off 下执行 → `pack_oids` 序列、`root_oids` 序列、`root_hash` 序列**逐项相同**；CAS 全部对象 `sha256` 摘要映射完全相同（24 个对象）；两跑 `verify.ok`/`proof_verify.ok`/`entries` 均一致。
- **compaction 后**：`root_hash` 与 compaction 前相同（见 3.3），`entries` 相同，`verify.ok=true`。
- 结论口径：缓存仅影响内存查询路径，不进入任何编码字节 / root hash。

## 5. 回归（轻量）

| 套件 | 结果 |
|---|---|
| `tests/test_cui_root.py`（tree 契约 / root / verify / proof） | rc=0，0.861s |
| `tests/test_cui_storage_native.py` | rc=0，0.556s |
| f38 定向 pytest：`test_cui_core.py` + `test_cui_root.py` + `test_cui_adapters.py` + `test_cui_anti_disaster.py` | rc=0，14.47s，**103 passed, 37 subtests passed** |

## 6. 1e4 冒烟（非全 benchmark）

- 10000 entries：`build` 0.404s；10 次 apply 各 ~1.3–2.2ms（第 8 次为 compaction，0.585s，见残留）。
- 每次 apply 后 `pack_chain_depth` depth 序列 `2,3,4,5,6,7,8,1,2,3`（≤8），depth 探针内 **0 次 pack 读**；`entries`=10000、`verify.ok=true`；进程 RSS 84.6MB。
- 本 case 运行前 `acquire` / finally `release` `test_reports\_harness\heavy_case_lock.py`（owner `GL-C-WP09-LEAF-F`）；未跑 1e6 / dev / live，未 pip，子进程均无窗旗标。

## 7. 残留 / 边界（不在本叶范围）

1. **compaction 本身仍是 O(n)**：`_rebuild_pack` 需扫描可达节点集（1e4 时 0.585s，10 次 apply 中的第 8 次）。这是 WP-08 retention 的既有代价，非本叶 O(chain) 修复目标；是否需另立项由测量/规划侧裁决。
2. **memo 不随 GC tombstone 失效**：pack 内容寻址且 GC 对活 root 保留整链，故 depth 不会变；死链被 GC 后 memo 残留项只会占 LRU 名额（上限 8192），`_pack_chain_depth` 命中不回源校验。
3. **GC 路径 `_load_pack_into_view`** 把 pack 记为“已加载”但不写 depth；此后首次 depth 探针会冷走一次补齐（正确，仅一次）。
4. **未做**：Δ100 median ≤50ms 判定、cache-off“红先证”阈值复现（>50ms）、1e6/dev/live —— 归测量叶 / 独立核验叶。
5. 独立核验：本报告结论均为自建脚本自测，**未经独立复核**，不构成闭合结论。
