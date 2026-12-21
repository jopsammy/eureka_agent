"""Minimal CAS + persistent tree + journal prototype.

Stdlib only (Python 3.13). Blobs live on the filesystem (sha256 named,
two-phase rename). Persistent tree nodes live in a sqlite table keyed by
content id (the node id is sha256 of the node serialization). The root id
is persisted to a single 32-byte file via atomic replace.

Design notes:
  * Every directory is a persistent 16-ary radix trie keyed by
    sha256(entry-name) (64 nibbles).  A node is either
      - a leaf bucket: {name -> (kind, target_oid)}  (collision safe), or
      - a branch: {nibble -> child_node_oid} (<= 16 children).
  * node id = sha256(serialized node), i.e. a CAS content id.
  * Updating one path rebuilds only the nodes along (path components x
    trie depth) => O(path depth) node rebuilds, independent of total F.
  * Files store their content blob oid directly in the leaf.
"""

import hashlib
import json
import os
import sqlite3
import struct
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

EMPTY_ROOT = hashlib.sha256(b"EMPTY_DIR").digest()

KIND_FILE = 0
KIND_DIR = 1


def sha(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def _nib(key: bytes, i: int) -> int:
    b = key[i >> 1]
    return (b >> 4) if (i & 1) == 0 else (b & 0x0F)


class Deadline:
    def __init__(self, seconds: float):
        self.end = time.perf_counter() + seconds
        self.seconds = seconds

    def check(self):
        if time.perf_counter() > self.end:
            raise TimeoutError("deadline %.1fs exceeded" % self.seconds)


class Store:
    def __init__(self, base, fsync=True, sync_db=True):
        self.base = base
        self.blob_dir = os.path.join(base, "blobs")
        self.tmp_dir = os.path.join(base, "tmp")
        os.makedirs(self.blob_dir, exist_ok=True)
        os.makedirs(self.tmp_dir, exist_ok=True)
        self.db_path = os.path.join(base, "nodes.db")
        self.db = sqlite3.connect(self.db_path)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=%s" % ("FULL" if sync_db else "OFF"))
        self.db.execute("PRAGMA cache_size=-262144")   # 256 MB page cache
        self.db.execute("PRAGMA temp_store=MEMORY")
        self.db.execute("PRAGMA mmap_size=268435456")  # 256 MB mmap read
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS nodes(oid BLOB PRIMARY KEY, data BLOB NOT NULL)"
        )
        self.db.commit()
        self.fsync = fsync
        self.sync_db = sync_db
        self.cache = {}          # oid -> serialized node
        self.dirty = {}          # oid -> serialized node (not yet in db)
        self._shards = set()
        self._lock = threading.Lock()
        self.root_path = os.path.join(base, "ROOT")
        self.journal_path = os.path.join(base, "journal.jsonl")
        self.root = self._load_root()
        self.stats = {
            "blob_writes": 0,
            "blob_dedup_hits": 0,
            "node_writes": 0,
            "node_reads_db": 0,
            "tree_puts": 0,
        }

    # ---------- lifecycle ----------
    def _load_root(self):
        try:
            with open(self.root_path, "rb") as f:
                r = f.read(32)
            return r if len(r) == 32 else EMPTY_ROOT
        except FileNotFoundError:
            return EMPTY_ROOT

    def close(self):
        self.flush_nodes()
        self.db.close()

    # ---------- blob layer ----------
    def _blob_path(self, oid: bytes) -> str:
        # single-level 2-hex shard: 256 dirs max (pre-created lazily).
        h = oid.hex()
        d = os.path.join(self.blob_dir, h[:2])
        if d not in self._shards:
            with self._lock:
                if d not in self._shards:
                    os.makedirs(d, exist_ok=True)
                    self._shards.add(d)
        return os.path.join(d, h)

    def write_blob(self, data: bytes, fsync=None) -> bytes:
        oid = sha(data)
        p = self._blob_path(oid)
        if os.path.exists(p):
            with self._lock:
                self.stats["blob_dedup_hits"] += 1
            return oid
        tmp = os.path.join(self.tmp_dir, uuid.uuid4().hex)
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            if self.fsync if fsync is None else fsync:
                os.fsync(f.fileno())
        os.replace(tmp, p)  # atomic on Windows (MoveFileEx REPLACE_EXISTING)
        with self._lock:
            self.stats["blob_writes"] += 1
        return oid

    def write_blobs(self, datas, workers=16):
        """Parallel two-phase blob writes. Returns oids in input order."""
        datas = list(datas)
        if workers <= 1 or len(datas) <= 1:
            return [self.write_blob(d) for d in datas]
        with ThreadPoolExecutor(max_workers=min(workers, len(datas))) as ex:
            return list(ex.map(self.write_blob, datas))

    def read_blob(self, oid: bytes) -> bytes:
        with open(self._blob_path(oid), "rb") as f:
            return f.read()

    # ---------- node layer ----------
    def _register(self, oid, data):
        if oid not in self.cache:
            self.cache[oid] = data
        if oid not in self.dirty:
            self.dirty[oid] = data
        return oid

    def make_leaf(self, entries) -> bytes:
        # entries: dict bytes-name -> (kind, target_oid)
        names = sorted(entries)
        buf = bytearray(b"L")
        buf += struct.pack(">H", len(names))
        for n in names:
            kind, target = entries[n]
            buf += struct.pack(">H", len(n)) + n + bytes([kind]) + target
        data = bytes(buf)
        return self._register(sha(data), data)

    def make_branch(self, children) -> bytes:
        # children: dict nibble -> child_oid
        buf = bytearray(b"B")
        buf += struct.pack(">H", len(children))
        for nib in sorted(children):
            buf += bytes([nib]) + children[nib]
        data = bytes(buf)
        return self._register(sha(data), data)

    def load_node(self, oid: bytes) -> bytes:
        if oid == EMPTY_ROOT:
            return b"E"
        d = self.cache.get(oid)
        if d is not None:
            return d
        row = self.db.execute("SELECT data FROM nodes WHERE oid=?", (oid,)).fetchone()
        if row is None:
            raise KeyError("missing node %s" % oid.hex())
        self.stats["node_reads_db"] += 1
        self.cache[oid] = row[0]
        return row[0]

    def flush_nodes(self, deadline=None, chunk=50000):
        if not self.dirty:
            return 0
        items = list(self.dirty.items())
        total = len(items)
        if chunk and chunk > 0:
            for i in range(0, total, chunk):
                if deadline:
                    deadline.check()
                self.db.executemany(
                    "INSERT OR IGNORE INTO nodes(oid,data) VALUES(?,?)",
                    items[i:i + chunk],
                )
                self.db.commit()
        else:
            # bulk load: sort by primary key so b-tree inserts are sequential
            items.sort(key=lambda kv: kv[0])
            self.db.executemany(
                "INSERT OR IGNORE INTO nodes(oid,data) VALUES(?,?)", items
            )
            self.db.commit()
        self.stats["node_writes"] += total
        self.dirty.clear()
        return total

    def begin_bulk(self):
        """Bulk import mode: fewer fsyncs, no mid-transaction WAL autocheckpoint."""
        self.db.execute("PRAGMA synchronous=NORMAL")
        self.db.execute("PRAGMA wal_autocheckpoint=0")
        self.db.commit()

    def end_bulk(self):
        """Single-transaction flush + checkpoint, then restore FULL durability."""
        self.flush_nodes(chunk=0)
        self.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.commit()

    def compact(self):
        try:
            self.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            self.db.commit()
        except Exception:
            pass

    def _parse_leaf(self, data):
        cnt = struct.unpack(">H", data[1:3])[0]
        off = 3
        out = {}
        for _ in range(cnt):
            ln = struct.unpack(">H", data[off:off + 2])[0]
            off += 2
            name = data[off:off + ln]
            off += ln
            kind = data[off]
            off += 1
            target = data[off:off + 32]
            off += 32
            out[name] = (kind, target)
        return out

    def _parse_branch(self, data):
        cnt = struct.unpack(">H", data[1:3])[0]
        off = 3
        out = {}
        for _ in range(cnt):
            nib = data[off]
            off += 1
            out[nib] = data[off:off + 32]
            off += 32
        return out

    # ---------- trie (per-directory) ----------
    def _trie_get(self, node_oid, name: bytes, key: bytes, level=0):
        if node_oid == EMPTY_ROOT:
            return None
        data = self.load_node(node_oid)
        if data[0] == ord("L"):
            return self._parse_leaf(data).get(name)
        branch = self._parse_branch(data)
        child = branch.get(_nib(key, level))
        if child is None:
            return None
        return self._trie_get(child, name, key, level + 1)

    def _trie_put(self, node_oid, name: bytes, key: bytes, kind, target, level=0):
        if node_oid == EMPTY_ROOT:
            self.stats["tree_puts"] += 1
            return self.make_leaf({name: (kind, target)})
        data = self.load_node(node_oid)
        if data[0] == ord("L"):
            entries = self._parse_leaf(data)
            if name in entries:
                if entries[name] == (kind, target):
                    return node_oid
                entries[name] = (kind, target)
                self.stats["tree_puts"] += 1
                return self.make_leaf(entries)
            # split leaf
            old_names = list(entries)
            # try same key (sha256 collision bucket): insert into bucket
            old_key = sha(old_names[0]) if old_names else None
            if old_key == key:
                entries[name] = (kind, target)
                self.stats["tree_puts"] += 1
                return self.make_leaf(entries)
            i = level
            while i < 64 and _nib(old_key, i) == _nib(key, i):
                i += 1
            new_leaf = self.make_leaf({name: (kind, target)})
            node = self.make_branch(
                {_nib(old_key, i): node_oid, _nib(key, i): new_leaf}
            )
            for j in range(i - 1, level - 1, -1):
                node = self.make_branch({_nib(key, j): node})
            self.stats["tree_puts"] += 1
            return node
        # branch
        branch = self._parse_branch(data)
        nib = _nib(key, level)
        child = branch.get(nib, EMPTY_ROOT)
        new_child = self._trie_put(child, name, key, kind, target, level + 1)
        if new_child == child:
            return node_oid
        branch[nib] = new_child
        self.stats["tree_puts"] += 1
        return self.make_branch(branch)

    def tree_get(self, root: bytes, path: str):
        parts = path.split("/")
        cur = root
        for p in parts[:-1]:
            e = self._trie_get(cur, p.encode(), sha(p.encode()))
            if e is None or e[0] != KIND_DIR:
                return None
            cur = e[1]
        e = self._trie_get(cur, parts[-1].encode(), sha(parts[-1].encode()))
        if e is None or e[0] != KIND_FILE:
            return None
        return e[1]

    def _put_dir(self, dir_oid, parts, content_oid, idx, deadline=None):
        name = parts[idx].encode()
        key = sha(name)
        if idx == len(parts) - 1:
            return self._trie_put(dir_oid, name, key, KIND_FILE, content_oid)
        e = self._trie_get(dir_oid, name, key)
        if e is not None and e[0] == KIND_DIR:
            child = e[1]
        else:
            child = EMPTY_ROOT
        new_child = self._put_dir(child, parts, content_oid, idx + 1, deadline)
        if e is not None and e[1] == new_child and e[0] == KIND_DIR:
            return dir_oid
        return self._trie_put(dir_oid, name, key, KIND_DIR, new_child)

    def tree_put(self, root: bytes, path: str, content_oid: bytes, deadline=None):
        return self._put_dir(root, path.split("/"), content_oid, 0, deadline)

    # ---------- enumeration / diff ----------
    def enum_entries(self, node_oid, deadline=None):
        if node_oid == EMPTY_ROOT:
            return {}
        data = self.load_node(node_oid)
        if data[0] == ord("L"):
            return dict(self._parse_leaf(data))
        out = {}
        for child in self._parse_branch(data).values():
            out.update(self.enum_entries(child, deadline))
        return out

    def diff(self, root_a: bytes, root_b: bytes, deadline=None):
        out = []
        self._diff_dir(root_a, root_b, "", out, deadline)
        return out

    def _diff_dir(self, a, b, prefix, out, deadline=None):
        if a == b:
            return
        if deadline:
            deadline.check()
        ea = self.enum_entries(a, deadline)
        eb = self.enum_entries(b, deadline)
        for name in sorted(set(ea) | set(eb)):
            pa = ea.get(name)
            pb = eb.get(name)
            if pa == pb:
                continue
            sp = prefix + name.decode("utf-8", "surrogateescape")
            if pa is None or pb is None:
                out.append(sp)  # added or removed (dir => whole subtree)
            elif pa[0] == KIND_FILE and pb[0] == KIND_FILE:
                out.append(sp)
            elif pa[0] == KIND_DIR and pb[0] == KIND_DIR:
                self._diff_dir(pa[1], pb[1], sp + "/", out, deadline)
            else:
                out.append(sp)  # kind change

    # ---------- journal / root / checkpoint ----------
    def append_journal(self, records):
        if not records:
            return
        line = "".join(
            json.dumps(r, separators=(",", ":"), sort_keys=True) + "\n"
            for r in records
        )
        with open(self.journal_path, "a", encoding="utf-8") as f:
            f.write(line)
            f.flush()
            if self.fsync:
                os.fsync(f.fileno())

    def save_root(self, root: bytes):
        tmp = self.root_path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(root)
            f.flush()
            if self.fsync:
                os.fsync(f.fileno())
        os.replace(tmp, self.root_path)  # O(1) atomic swap
        self.root = root

    def checkpoint(self, seq, writes, deadline=None, journal=True, workers=16):
        """writes: dict path -> bytes. Returns (new_root, timing dict)."""
        t0 = time.perf_counter()
        root = self.root
        records = []
        items = list(writes.items())
        tb = time.perf_counter()
        oids = self.write_blobs([d for _, d in items], workers=workers)
        t_blob = time.perf_counter() - tb
        t_tree = 0.0
        for (path, data), oid in zip(items, oids):
            if deadline:
                deadline.check()
            old = self.tree_get(root, path)
            tt = time.perf_counter()
            root = self.tree_put(root, path, oid, deadline)
            t_tree += time.perf_counter() - tt
            records.append(
                {
                    "seq": seq,
                    "path": path,
                    "before_oid": old.hex() if old else None,
                    "after_oid": oid.hex(),
                    "ts": time.time(),
                }
            )
        t_flush0 = time.perf_counter()
        self.flush_nodes()
        t_flush = time.perf_counter() - t_flush0
        t_j0 = time.perf_counter()
        if journal:
            self.append_journal(records)
        t_journal = time.perf_counter() - t_j0
        t_r0 = time.perf_counter()
        self.save_root(root)
        t_root = time.perf_counter() - t_r0
        return root, {
            "total": time.perf_counter() - t0,
            "blob": t_blob,
            "tree": t_tree,
            "flush_nodes": t_flush,
            "journal": t_journal,
            "root": t_root,
            "n": len(writes),
        }

    # ---------- cdc helpers ----------
    _GEAR = None

    @classmethod
    def _gear(cls):
        if cls._GEAR is None:
            # splitmix64-derived deterministic 32-bit table (good mixing so
            # content-defined boundaries do not degenerate on constant input)
            x = 0x9E3779B97F4A7C15
            t = []
            for _ in range(256):
                x = (x + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
                z = x
                z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
                z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
                z ^= z >> 31
                t.append(z & 0xFFFFFFFF)
            cls._GEAR = t
        return cls._GEAR

    @classmethod
    def chunk_cdc(cls, data: bytes, min_size=4096, max_size=65536, mask_bits=13):
        """Content-defined chunking via gear rolling hash. (offset, chunk) list."""
        if not data:
            return [(0, b"")]
        g = cls._gear()
        mask = (1 << mask_bits) - 1
        chunks = []
        n = len(data)
        i = 0
        while i < n:
            j = min(i + max_size, n)
            h = 0
            k = i
            warm = min(i + min_size, j)
            while k < warm:
                h = ((h << 1) + g[data[k]]) & 0xFFFFFFFF
                k += 1
            while k < j:
                h = ((h << 1) + g[data[k]]) & 0xFFFFFFFF
                k += 1
                if (h & mask) == 0:
                    break
            chunks.append((i, data[i:k]))
            i = k
        return chunks
