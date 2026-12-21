"""Shared helpers for M2-d delta-chain / RTO experiments.

Content model (matches measured dev distribution):
  * write  content p50 3.9 KB   -> base version content length 3900 B
  * edit   new-string p50 330 B -> per-version replacement length ~330 B
  * patch  p50 987 B            -> serialized patch blob length 987 B

Patch is self-describing and reversible:
  magic "P1" | off u32 | del_len u32 | ins_len u32 | old_bytes | new_bytes | pad
  forward:  content[:off] + new_bytes + content[off+del_len:]
  reverse:  content[:off] + old_bytes + content[off+ins_len:]
`del_len == ins_len` so content length is stable across the chain.

Blobs are stored zlib-compressed inside the CAS (cold-compressed tier model);
the CAS core itself is the copied prototype, unmodified.
"""

import hashlib
import struct
import zlib

MAGIC = b"P1"
ALPHABET = b"abcdefghijklmnopqrstuvwxyz0123456789_ABCDEFGHIJKLMNOPQRSTUVWXYZ-./:"


def sha_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compress(data: bytes) -> bytes:
    return zlib.compress(data, 6)


def decompress(data: bytes) -> bytes:
    return zlib.decompress(data)


class Rng:
    """Tiny deterministic xorshift PRNG (no numpy dependency)."""

    def __init__(self, seed):
        self.s = (seed & 0xFFFFFFFFFFFFFFFF) or 0x9E3779B97F4A7C15

    def next_u64(self):
        x = self.s
        x ^= (x << 13) & 0xFFFFFFFFFFFFFFFF
        x ^= x >> 7
        x ^= (x << 17) & 0xFFFFFFFFFFFFFFFF
        self.s = x & 0xFFFFFFFFFFFFFFFF
        return self.s

    def randint(self, lo, hi):
        return lo + self.next_u64() % (hi - lo + 1)

    def randbytes(self, n):
        out = bytearray(n)
        for i in range(n):
            out[i] = ALPHABET[self.next_u64() % len(ALPHABET)]
        return bytes(out)


def make_text(size: int, seed: int) -> bytes:
    """Compressible text-like content of exactly `size` bytes (code-ish lines)."""
    r = Rng(seed)
    out = bytearray()
    while len(out) < size:
        line = b"def fn_%08x(x):  # %s\n" % (r.next_u64() & 0xFFFFFFFF, r.randbytes(24))
        out += line
    return bytes(out[:size])


def make_patch(old: bytes, off: int, length: int, new_bytes: bytes,
               target_len: int = 987) -> bytes:
    """Build a reversible forward patch; padded to target_len (p50 987 B)."""
    old_seg = old[off:off + length]
    assert len(old_seg) == length
    assert len(new_bytes) == length
    head = MAGIC + struct.pack(">III", off, length, length)
    body = head + old_seg + new_bytes
    if len(body) > target_len:
        raise ValueError("patch body %d > target %d" % (len(body), target_len))
    pad = b"\x00" * (target_len - len(body))
    return body + pad


def parse_patch(patch: bytes):
    assert patch[:2] == MAGIC, "bad patch magic"
    off, del_len, ins_len = struct.unpack(">III", patch[2:14])
    pos = 14
    old_seg = patch[pos:pos + del_len]
    pos += del_len
    new_seg = patch[pos:pos + ins_len]
    return off, del_len, ins_len, old_seg, new_seg


def apply_fwd(content: bytes, patch: bytes) -> bytes:
    off, del_len, ins_len, _old, new = parse_patch(patch)
    return content[:off] + new + content[off + del_len:]


def apply_rev(content: bytes, patch: bytes) -> bytes:
    off, del_len, ins_len, old, _new = parse_patch(patch)
    return content[:off] + old + content[off + ins_len:]


def make_chain(base_len: int, n_versions: int, seed: int, edit_len: int = 330,
               patch_len: int = 987):
    """Return (contents[0..n_versions], fwd_patches[0..n_versions-1],
               rev_patches[0..n_versions-1]).

    versions: 0 = base full content, v = content after v edits.
    fwd[i] transforms v_i -> v_{i+1}; rev[i] transforms v_{i+1} -> v_i.
    """
    r = Rng(seed)
    contents = [make_text(base_len, seed * 7919 + 1)]
    fwd, rev = [], []
    for i in range(n_versions):
        cur = contents[-1]
        lo = 64
        hi = len(cur) - edit_len - 64
        off = r.randint(lo, hi)
        new_bytes = r.randbytes(edit_len)
        p = make_patch(cur, off, edit_len, new_bytes, target_len=patch_len)
        # self-check reversibility on build
        assert apply_fwd(cur, p) == cur[:off] + new_bytes + cur[off + edit_len:]
        nxt = apply_fwd(cur, p)
        assert apply_rev(nxt, p) == cur, "reverse patch mismatch at %d" % i
        contents.append(nxt)
        fwd.append(p)
        rev.append(p)
    return contents, fwd, rev
