import socket
import sys

print("python:", sys.version.split()[0])
ok = 0
for label, fn in (
    ("connect(93.184.216.34:80)", lambda: socket.socket().connect(("93.184.216.34", 80))),
    ("getaddrinfo(example.com)", lambda: socket.getaddrinfo("example.com", 80)),
    ("create_connection(example.com:80)", lambda: socket.create_connection(("example.com", 80), 2)),
):
    try:
        fn()
        print("GUARD NOT ACTIVE ->", label, "succeeded")
    except RuntimeError as exc:
        print("GUARD ACTIVE ->", label, "raised:", exc)
        ok += 1
    except Exception as exc:  # noqa: BLE001
        print("OTHER ERROR ->", label, type(exc).__name__, exc)
print("guarded=%d/3" % ok)
