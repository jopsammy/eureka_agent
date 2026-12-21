# GL-C 路 WP-08 澧為噺濂戠害锛圕-AD-14 / WM 鏁村悎 + fs 浠ょ墝锛?
- 鏃ユ湡锛?026-11-15
- 渚濇嵁锛氫汉绫昏鍐炽€岀敤 WP-06 瀹屾垚 C-AD-14/WM 鍙屾姇褰卞璐︼紱WP08-FS 鍏堝彇 GL-A 浠ょ墝銆?- 鍙樻洿妗ｏ細`.trae/documents/20261115_妯″潡14_WP08_CAD14_WM.md`
- 浣滅敤锛歛ddendum 鍒?`GL_C_WP08_GROUP_CONTRACT.md`

## 1. WM 鍙屾姇褰卞璐︼紙鏈疆锛?
| 椤?| 鍐呭 |
|---|---|
| 钀界偣 | `cui/compat.py::TrackARuntime.reconcile_manifests(manifests, *, cui_seq=None, cui_root=None)` |
| CUI 渚?| `status()` 鐨?`last_seq`/`last_root`/`watermarks{q_event,q_write}` |
| 绱㈠紩渚?| WP-06 `manifest()` 姣忔潯 `generation/rows/status/root_hash/input_watermark` |
| 瀵硅处瑙勫垯 | 鈶?`input_watermark.q_event/q_write` 闈炶礋涓?鈮?CUI 姘翠綅锛涒憽 `generation` 鍗曡皟锛涒憿 `complete` 鐗?`root_hash` 闈炵┖锛涒懀 `failed` 甯?`error_code`锛涒懁 浣嶅浘/缂虹墖鏄惧紡 |
| **杈圭晫** | CUI `last_root` 涓庣储寮?`root_hash` 鏄?*涓嶅悓鎵胯**锛屼笉鍒ょ瓑锛涘彧瀵硅处姘翠綅/瀹屾暣鎬э紱杈撳嚭 `projection_note` 鏄惧紡璇存槑 |
| 绾㈠厛璇?| 姘翠綅瓒婄晫/鍥為€€銆乧omplete 缂?root銆乫ailed 缂?error_code 鈫?`consistent=False` + reason锛涙棤妫€鏌ユ椂蹇呫€岄敊鍒や竴鑷淬€?|

## 2. C-AD-14 鍥涙寚鏍囷紙鏈疆锛?
| 鎸囨爣 | 闂?| 瑙傛祴 |
|---|---|---|
| preempt p95 | 鈮?0ms | 瀵硅处 slice 杩愯鏈熼棿鏌ヨ锛堟敞鍏ヤ唬鐞嗭級p95 |
| 娉ㄥ叆 ratio | 鈮?.0 | p95(瀵硅处鏈? / p95(绌洪棽) |
| slice | 鈮?0s | 鍗曡疆 `reconcile_manifests` 澧?|
| RSS | <1GB | 杩涚▼ RSS |

- 鍥涢」**鍚屾椂**鎴愮珛鎵?PASS锛涚己澶辫娴嬮潰 鈫?`UNDECIDABLE`锛堜笉寰楃‖鍑戯級銆傛敞鍏ヤ唬鐞嗕笌闈炴敞鍏ュ櫒鎺ョ嚎椤绘樉寮忔爣娉ㄣ€?
## 3. WP08-FS锛坒s 閫€褰癸級

- 闇€鍐?`cui/adapters/fs/**` + runtime **fs 鍗曞垎鏀?* 鈫?**鍏堝彇 GL-A 鏂囦欢浠ょ墝**銆?- 鏈彇浠ょ墝锛?*涓嶅啓**銆佸彧鍥炴姤璇锋眰涓庡啿绐侀潰锛涗笉寰楄秺鏉冦€?
## 4. 娈嬪樊锛堜繚鐣欙級

- `WP08-G7-STALE`锛欸-7 杈俱€岄潪 ready銆嶏紙degraded+CUI-E-213锛夛紝`root_pointer.stale` 瀛楁浠?null锛堥渶 runtime 鎺ョ嚎锛夈€?- `WP08-CAD16`锛歨ealthz O(1) PASS锛? 鎬佷粎 4 鎬佹湁 producer 鈫?PARTIAL銆?- R4 璺ㄧ墖 2PC 闈炲師瀛愩€?
## 5. 鍐欓潰

鍏佽锛歚cui/adapters/sqlite/storage.py`銆乣u0_anchor_index.py`銆乣cui/compat.py`銆乣cui/adapters/fs/**`锛?*浠呬护鐗屽悗**锛夈€乣landing/GL_C/WP08/**`銆?绂佹锛歚runtime/tree/nodes/cbor`锛堥櫎 fs 鍗曞垎鏀护鐗岋級銆乣public/**`銆乣.anchors/**`銆乣.eureka/**`銆乧herry銆乣.trae/rules/**`銆乣.trae/specs/**`銆佹牴 `AGENTS.md`銆乣current-note.md`銆?
## 6. 本轮叶台账（task_id 由 GL-C 逐字捕获）

| 叶 | task_id | 状态 | 第二落点 |
|---|---|---|---|
| Leaf-3 WM/C-AD-14 | `ses_e2001831fffeEuhmzc2oORehuP` | 已完成（WM 4 红先证；C-AD-14 代理四项 PASS；1e4） | `impl/wm/LEAF3_REPORT.md` |
| Leaf-4 独立核验（全局） | `ses_e1ff96f24ffen28MmsVRym2s4l` | 已完成（WM PASS；C-AD-14 条件性） | `impl/wm/verify/VERIFY_WM.md` + `../WP07/impl/lock/verify/VERIFY_LOCK.md` |


