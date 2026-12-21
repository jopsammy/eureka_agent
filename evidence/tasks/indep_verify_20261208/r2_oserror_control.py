"""R2 red-control (stdlib): reproduce the EXACT old poison.
Old producer loop: each iteration calls readline after a per-step timeout.
1st timed-out read -> TimeoutError (old code catches & continues).
2nd read on the now-POISONED buffered reader -> OSError('cannot read from timed
out object'), which old code does NOT catch -> transport_error -> rc0.
The single-read-thread fix sets the stream socket to blocking and never lets the
buffered reader time out mid-stream, so this poison path cannot occur."""
import http.server
import socketserver
import threading
import time
import http.client


class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(b'data: {"type":"one"}\n\n')
        self.wfile.flush()
        time.sleep(4.0)  # long idle, socket stays OPEN
        try:
            self.wfile.write(b'data: {"type":"two"}\n\n')
            self.wfile.flush()
        except Exception:
            pass
        self.close_connection = True


srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
srv.daemon_threads = True
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()

conn = http.client.HTTPConnection("127.0.0.1", port, timeout=0.5)
conn.request("GET", "/api/event", headers={"Accept": "text/event-stream"})
resp = conn.getresponse()
print("status =", resp.status)
print("line1 =", repr(resp.readline()))
print("line2 =", repr(resp.readline()))
time.sleep(1.0)
for i in range(1, 4):
    t0 = time.time()
    try:
        r = resp.readline()
        print("read#%d NO RAISE ->" % i, repr(r), "dt=%.2fs" % (time.time() - t0))
    except BaseException as e:
        print("read#%d RAISED %s : %r  (is OSError=%s) dt=%.2fs"
              % (i, type(e).__name__, str(e), isinstance(e, OSError), time.time() - t0))
try:
    conn.close()
except Exception:
    pass
srv.shutdown()
srv.server_close()
