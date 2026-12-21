"""C7: bind the local mp4 artifact to the server-side task by streaming the
signed OSS content_url returned by the read-only query endpoint and comparing
sha256 with the file on disk. Read-only download, zero API cost, no generation.
The signed URL is NEVER printed in full.
"""
import hashlib
import json
import subprocess
import sys

ADAPTER = "宣传模块/adapters/mmx_video.py"
TASK = "472102821290621"
LOCAL = r"宣传模块\out\video\v2-generate_20261209_183233.mp4"

p = subprocess.run([sys.executable, ADAPTER, "query", "--task-id", TASK, "--json"],
                   capture_output=True, timeout=120)
data = json.loads((p.stdout + p.stderr).decode("utf-8", "replace").strip().splitlines()[-1])
url = data.get("content_url")
print("query rc:", p.returncode, "| status:", data.get("status"))
print("content_url host:", url.split("/")[2] if url else None,
      "| url len:", len(url) if url else 0)

import requests  # noqa: E402

h = hashlib.sha256()
total = 0
with requests.get(url, stream=True, timeout=60) as resp:
    print("http:", resp.status_code, "| content-length:",
          resp.headers.get("Content-Length"), "| type:", resp.headers.get("Content-Type"))
    for chunk in resp.iter_content(1 << 16):
        if chunk:
            h.update(chunk)
            total += len(chunk)

with open(LOCAL, "rb") as fh:
    lh = hashlib.sha256()
    while True:
        b = fh.read(1 << 20)
        if not b:
            break
        lh.update(b)

print("server bytes:", total, "| server sha256:", h.hexdigest())
print("local  bytes:", __import__("os").path.getsize(LOCAL), "| local  sha256:", lh.hexdigest())
print("MATCH:", h.hexdigest() == lh.hexdigest() and total == __import__("os").path.getsize(LOCAL))
