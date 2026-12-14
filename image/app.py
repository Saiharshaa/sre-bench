#!/usr/bin/env python3
"""orders-api: a tiny service with the dependencies real services have (config, secrets, DNS, disk, lock, port)."""

import http.server
import json
import os
import socket
import sys
import time

CONF = "/etc/orders/orders.conf"
cfg = dict(l.strip().split("=", 1) for l in open(CONF) if "=" in l and not l.startswith("#"))
token = os.environ.get("ORDERS_TOKEN")
if not token:
    sys.exit("ORDERS_TOKEN not set")
log_path = cfg.get("log_file", "/var/log/orders/app.log")
lock = "/run/orders/orders.lock"
if os.path.exists(lock):
    sys.exit(f"lock file {lock} exists: another instance running?")
open(lock, "w").write(str(os.getpid()))
log = open(log_path, "a", buffering=1)
log.write(f"{time.ctime()} start pid={os.getpid()}\n")


def hosts_lookup(name):
    for path in ("/etc/hosts", "/etc/hosts.orders"):
        if os.path.exists(path):
            for line in open(path):
                parts = line.split()
                if len(parts) > 1 and name in parts[1:]:
                    return parts[0]
    return socket.gethostbyname(name)


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            db = hosts_lookup(cfg["db_host"])
            log.write(f"{time.ctime()} {self.path} db={db}\n")
            body, code = json.dumps({"status": "ok", "db": db}), 200
        except Exception as e:  # noqa: BLE001
            body, code = json.dumps({"status": "error", "error": str(e)}), 503
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *a):
        pass


try:
    http.server.ThreadingHTTPServer(("127.0.0.1", int(cfg.get("port", 8080))), H).serve_forever()
finally:
    os.path.exists(lock) and os.remove(lock)
