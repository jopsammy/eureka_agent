# -*- coding: utf-8 -*-
import socket
for host in ("127.0.0.1", "0.0.0.0"):
    for port in (8871, 8872, 8870):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((host, port))
            print("bind ok", host, port)
        except OSError as exc:
            print("bind FAIL", host, port, repr(exc))
        finally:
            s.close()
