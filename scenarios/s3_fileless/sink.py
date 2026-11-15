#!/usr/bin/env python3
"""In-lab exfiltration sink for S3. Runs on the node, captures the data the fileless payload POSTs, and logs it.

    python3 sink.py <port> <logfile>

This is the controlled, in-lab stand-in for the attacker's collection server. It receives data over the lab
network only; nothing leaves the VM.
"""
import http.server
import socketserver
import sys
from datetime import datetime, timezone

port = int(sys.argv[1])
logfile = sys.argv[2]


class Handler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n).decode("utf-8", "replace")
        with open(logfile, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now(timezone.utc).isoformat()} from {self.client_address[0]}: {body}\n")
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        return


socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(("0.0.0.0", port), Handler) as httpd:
    httpd.serve_forever()
