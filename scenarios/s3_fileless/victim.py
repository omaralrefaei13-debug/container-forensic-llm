#!/usr/bin/env python3
"""S3 victim: a small web application that keeps a session token and recent request data in process memory.

Stands in for the paper's NGINX worker — the process whose address space the fileless payload reads. It writes
nothing sensitive to disk; the token and the per-request data live only in the process heap, which is exactly
what the snapshot chain preserves and what the attacker's /proc/<pid>/mem payload targets.
"""
import http.server
import socketserver

# Sensitive material held only in memory (never written to disk or logged).
SESSION_TOKEN = "X-Session-Token: 9f2c1ae7b4d08c6f5e3a21d7"
recent_requests = []


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        recent_requests.append(self.path)
        del recent_requests[:-50]
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK\n")

    def log_message(self, *args):
        return


if __name__ == "__main__":
    # single-threaded on purpose: a threaded server makes CRIU checkpointing slow/unstable (each thread must be
    # frozen and dumped). DSVW's single-threaded server checkpoints in ~1.5 s; a threaded one hung for minutes.
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("0.0.0.0", 8080), Handler) as httpd:
        httpd.serve_forever()
