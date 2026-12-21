import hashlib
import os

TARGETS = [
    r"宣传模块\out\image\h3-generate_20261209_183142.jpg",
    r"宣传模块\out\video\v2-generate_20261209_183233.mp4",
]

MAGIC = {
    b"\xff\xd8\xff": "JPEG (SOI)",
    b"\x89PNG": "PNG",
    b"ID3": "MP3 (ID3)",
    b"RIFF": "RIFF container (WAV/AVI)",
    b"\x00\x00\x00": "MP4/ISO-BMFF (ftyp box starts with size)",
}

for rel in TARGETS:
    print("=" * 70)
    print("FILE:", rel)
    if not os.path.exists(rel):
        print("  !! NOT FOUND")
        continue
    size = os.path.getsize(rel)
    h = hashlib.sha256()
    with open(rel, "rb") as fh:
        while True:
            b = fh.read(1 << 20)
            if not b:
                break
            h.update(b)
    with open(rel, "rb") as fh:
        head = fh.read(16)
    print("  bytes  :", size)
    print("  sha256 :", h.hexdigest())
    print("  head16 :", head.hex(), repr(head[:8]))
    for sig, name in MAGIC.items():
        if head.startswith(sig):
            print("  magic  :", name)
    if head[4:8] == b"ftyp":
        print("  magic  : ISO-BMFF / ftyp box ->", head[8:12].decode("latin-1"))
