import json
import socket
import socketserver
import sys
import threading
import time


def rpc(port, msg, timeout=1.0):
    """Send one JSON message to a node. Return its reply, or None if unreachable."""
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout) as s:
            s.sendall((json.dumps(msg) + "\n").encode())
            line = s.makefile().readline()
            return json.loads(line) if line else None
    except (OSError, ValueError):
        return None


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        line = self.rfile.readline()
        if line:
            reply = self.server.node.handle(json.loads(line))
            self.wfile.write((json.dumps(reply) + "\n").encode())


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


class Node:
    def __init__(self, port, cluster):
        self.port = port
        self.peers = [p for p in cluster if p != port]
        self.data = {}                 # key -> [timestamp, value]
        self.lock = threading.Lock()
        self.server = None

    def start(self):
        self.server = Server(("127.0.0.1", self.port), Handler)
        self.server.node = self
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.sync()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()

    def sync(self):
        """On start, copy the data we missed from every peer."""
        for p in self.peers:
            reply = rpc(p, {"cmd": "dump"})
            if reply:
                for key, (ts, value) in reply["data"].items():
                    self.apply(key, ts, value)

    def apply(self, key, ts, value):
        """Last write wins: keep the entry with the newest timestamp."""
        with self.lock:
            if key not in self.data or self.data[key][0] < ts:
                self.data[key] = [ts, value]

    def handle(self, m):
        cmd = m["cmd"]
        if cmd == "ping":
            return {"ok": True}
        if cmd == "dump":
            with self.lock:
                return {"ok": True, "data": dict(self.data)}
        if cmd == "get":
            with self.lock:
                entry = self.data.get(m["key"])
            return {"ok": True, "value": entry[1] if entry else None}
        if cmd == "alive":
            return {"ok": True, "alive": [p for p in self.peers if rpc(p, {"cmd": "ping"}, 0.3)]}
        if cmd == "put":
            replicated = "ts" in m             # a copy sent by another node
            ts = m["ts"] if replicated else time.time_ns()
            self.apply(m["key"], ts, m["value"])
            acks = 1
            if not replicated:                 # we are the coordinator: copy to peers
                for p in self.peers:
                    r = rpc(p, {"cmd": "put", "key": m["key"], "value": m["value"], "ts": ts})
                    if r and r.get("ok"):
                        acks += 1
            return {"ok": True, "acks": acks}
        return {"ok": False, "error": f"unknown command {cmd}"}


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "serve":          # serve PORT PORT1 PORT2 ...
        node = Node(int(a[1]), [int(x) for x in a[2:]])
        node.start()
        print(f"node {node.port} up, peers {node.peers}")
        threading.Event().wait()
    elif len(a) == 4 and a[0] == "put":          # put PORT KEY VALUE
        print(rpc(int(a[1]), {"cmd": "put", "key": a[2], "value": a[3]}))
    elif len(a) == 3 and a[0] == "get":          # get PORT KEY
        print(rpc(int(a[1]), {"cmd": "get", "key": a[2]}))
    else:
        sys.exit("usage: node.py serve PORT CLUSTER_PORTS... | put PORT KEY VALUE | get PORT KEY")
