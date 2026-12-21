"""Phase 2: build version chains on top of the 70k baseline tree.

For each of DELTA_MAX chain paths we materialise:
  * v0 full content
  * one reversible patch per step v_i -> v_{i+1} (single blob serves both
    directions: forward uses `new`, reverse uses `old`)
  * full snapshots at the periodic-baseline versions {0,200} u mult(7) u mult(30)

Also one 200 KB "big file" chain for a direct comparison with L-CORE restore.
Writes raw/rto/env_manifest.json.  All blobs are zlib-compressed in the CAS.
"""

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cas_store import Store, Deadline  # noqa: E402
import rto_common as rc  # noqa: E402

INVEST = os.path.abspath(os.path.join(HERE, "..", ".."))
BENCH = os.path.join(INVEST, "_bench", "rto")
STORE = os.path.join(BENCH, "store")

DELTA_MAX = 100
N_VERSIONS = 200
BASE_LEN = 3900
EDIT_LEN = 330
PATCH_LEN = 987

BIG_PATH = "chains/big_200k.bin"
BIG_LEN = 200 * 1024
BIG_EDIT = 1024
BIG_PATCH_LEN = 3000


def baseline_versions(n, ks=(7, 30, 90)):
    vs = {0, n}
    for k in ks:
        v = 0
        while v <= n:
            vs.add(v)
            v += k
    return sorted(vs)


def main():
    dl = Deadline(280)
    t_all = time.perf_counter()
    st = Store(STORE, fsync=True, sync_db=True)
    assert st.root is not None

    versions_bs = baseline_versions(N_VERSIONS)
    print("baseline versions: %d %s..." % (len(versions_bs), versions_bs[:8]), flush=True)

    manifest = {
        "store": STORE,
        "delta_paths": DELTA_MAX,
        "versions": N_VERSIONS,
        "sizes": {"base_p50": BASE_LEN, "edit_new_p50": EDIT_LEN,
                  "patch_p50": PATCH_LEN},
        "baseline_versions": versions_bs,
        "paths": {},
        "big": {},
    }

    def put_blobs(datas):
        out = []
        for i in range(0, len(datas), 4000):
            dl.check()
            out.extend(st.write_blobs(datas[i:i + 4000], workers=16))
        return out

    # ---- chain paths ----
    for ci in range(DELTA_MAX):
        dl.check()
        path = "chains/c%03d.txt" % ci
        contents, fwd, _rev = rc.make_chain(BASE_LEN, N_VERSIONS,
                                             seed=1000 + ci, edit_len=EDIT_LEN,
                                             patch_len=PATCH_LEN)
        # blob payloads: [v0 full] + [patch x N] + [full snapshots at baselines>0]
        payloads = [rc.compress(contents[0])]
        payloads += [rc.compress(p) for p in fwd]
        extra_vs = [v for v in versions_bs if 0 < v <= N_VERSIONS]
        payloads += [rc.compress(contents[v]) for v in extra_vs]
        oids = put_blobs(payloads)
        base_oid = oids[0]
        patch_oids = oids[1:1 + N_VERSIONS]
        full_oids = {"0": base_oid.hex()}
        for v, oid in zip(extra_vs, oids[1 + N_VERSIONS:]):
            full_oids[str(v)] = oid.hex()
        manifest["paths"][path] = {
            "base_oid": base_oid.hex(),
            "patch_oids": [o.hex() for o in patch_oids],
            "full_oids": full_oids,
            "content_sha": [rc.sha_hex(c) for c in contents],
            "content_len": [len(c) for c in contents],
            "last_oid": full_oids[str(N_VERSIONS)],
        }
        # attach the chain head to the persistent tree (points at v200 full blob)
        st.root = st.tree_put(st.root, path, bytes.fromhex(full_oids[str(N_VERSIONS)]), dl)
        if ci % 20 == 0:
            print("[chain] %d/%d elapsed=%.1fs" % (ci + 1, DELTA_MAX,
                  time.perf_counter() - t_all), flush=True)

    # ---- big 200 KB chain (direct L-CORE comparison) ----
    contents, fwd, _rev = rc.make_chain(BIG_LEN, N_VERSIONS, seed=777,
                                         edit_len=BIG_EDIT, patch_len=BIG_PATCH_LEN)
    payloads = [rc.compress(contents[0])]
    payloads += [rc.compress(p) for p in fwd]
    extra_vs = [v for v in versions_bs if 0 < v <= N_VERSIONS]
    payloads += [rc.compress(contents[v]) for v in extra_vs]
    oids = put_blobs(payloads)
    full_oids = {"0": oids[0].hex()}
    for v, oid in zip(extra_vs, oids[1 + N_VERSIONS:]):
        full_oids[str(v)] = oid.hex()
    manifest["big"] = {
        "path": BIG_PATH,
        "base_oid": oids[0].hex(),
        "patch_oids": [o.hex() for o in oids[1:1 + N_VERSIONS]],
        "full_oids": full_oids,
        "content_sha": [rc.sha_hex(c) for c in contents],
        "content_len": [len(c) for c in contents],
        "last_oid": full_oids[str(N_VERSIONS)],
    }
    st.root = st.tree_put(st.root, BIG_PATH, bytes.fromhex(full_oids[str(N_VERSIONS)]), dl)

    print("[chain] flushing tree...", flush=True)
    st.flush_nodes()
    st.save_root(st.root)
    st.compact()
    manifest["root"] = st.root.hex()
    manifest["store_blob_writes"] = st.stats["blob_writes"]
    manifest["store_dedup_hits"] = st.stats["blob_dedup_hits"]
    st.close()

    # physical checks
    blob_files = 0
    blob_bytes = 0
    for root, _ds, fs in os.walk(os.path.join(STORE, "blobs")):
        for fn in fs:
            blob_files += 1
            blob_bytes += os.path.getsize(os.path.join(root, fn))
    manifest["blob_files"] = blob_files
    manifest["blob_bytes"] = blob_bytes
    manifest["env_build_s"] = round(time.perf_counter() - t_all, 2)
    for k in ("paths", "big"):
        assert manifest[k], "empty manifest section %s" % k
    top = manifest["paths"][list(manifest["paths"])[0]]
    assert len(top["patch_oids"]) == N_VERSIONS
    assert len(top["content_sha"]) == N_VERSIONS + 1
    assert str(N_VERSIONS) in top["full_oids"]
    with open(os.path.join(HERE, "env_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f)
    print(json.dumps({k: manifest[k] for k in
                      ("root", "blob_files", "blob_bytes", "env_build_s",
                       "store_blob_writes", "store_dedup_hits")}, indent=2))
    print("ELAPSED_S=%.2f" % (time.perf_counter() - t_all))


if __name__ == "__main__":
    main()
