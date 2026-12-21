# -*- coding: utf-8 -*-
import io

p = r"D:\eureka_agent\test_reports\guardian_land\live2\w4_acceptance.py"
s = io.open(p, encoding="utf-8").read()

s = s.replace('env=env2, port=CBPORT, sidecar_path=bp["sidecar"])',
              'env=env2, port=bport, sidecar_path=bp["sidecar"])')
s = s.replace('bh = bridge_health(CBPORT)', 'bh = bridge_health(bport)')
s = s.replace('"--stop", "--port", str(CBPORT), "--guard-path", bp["guard"],',
              '"--stop", "--port", str(bport), "--guard-path", bp["guard"],')
s = s.replace('cleanup["portBridgeListening"] = port_listening(CBPORT)',
              'cleanup["portBridgeListening"] = port_listening(bport)')

anchor = "def alive(pid):"
helper = '''def probe_bindable(port, host="127.0.0.1"):
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind((host, int(port)))
        return True
    except OSError:
        return False
    finally:
        sock.close()


def alive(pid):'''
s = s.replace(anchor, helper, 1)
io.open(p, "w", encoding="utf-8").write(s)
print("ok")
