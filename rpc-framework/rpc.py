import json
import socket
import struct
import threading

MAX_MESSAGE = 16 * 1024 * 1024


class RpcError(Exception):
    """The remote function raised an error (or the method does not exist)."""
    def __init__(self, type_, message):
        super().__init__(f"{type_}: {message}")
        self.type, self.remote_message = type_, message


class RpcTimeout(TimeoutError):
    pass


# ---------- the wire protocol: 4 bytes = length, then that many bytes of JSON ----------
def send_msg(sock, obj):
    data = json.dumps(obj).encode()
    sock.sendall(struct.pack(">I", len(data)) + data)


def recv_exact(sock, n):
    chunks = []
    while n:
        chunk = sock.recv(min(n, 65536))
        if not chunk:
            raise ConnectionError("connection closed")
        chunks.append(chunk)
        n -= len(chunk)
    return b"".join(chunks)


def recv_msg(sock):
    (size,) = struct.unpack(">I", recv_exact(sock, 4))
    if size > MAX_MESSAGE:
        raise ConnectionError("message too big")
    return json.loads(recv_exact(sock, size))


# ---------- server ----------
class Server:
    def __init__(self, host="127.0.0.1", port=0):
        self.methods = {"rpc.methods": lambda: sorted(self.methods)}      # a built-in method
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((host, port))
        self.sock.listen()
        self.sock.settimeout(0.2)                                         # lets stop() work
        self.host, self.port = self.sock.getsockname()
        self.running = False

    def register(self, fn=None, name=None):
        """Use as @server.register or @server.register(name="other_name")."""
        def add(f):
            self.methods[name or f.__name__] = f
            return f
        return add(fn) if fn else add

    def start(self):                                                      # run in the background
        self.running = True
        threading.Thread(target=self.accept_loop, daemon=True).start()
        return self

    def serve_forever(self):                                              # run in the foreground
        self.running = True
        try:
            self.accept_loop()
        except KeyboardInterrupt:
            pass

    def stop(self):
        self.running = False

    def accept_loop(self):
        while self.running:
            try:
                conn, _ = self.sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            conn.settimeout(None)
            threading.Thread(target=self.handle_connection, args=(conn,), daemon=True).start()
        self.sock.close()

    def handle_connection(self, conn):
        with conn:
            while self.running:
                try:
                    request = recv_msg(conn)
                except (ConnectionError, OSError):
                    return                                                # the client left
                except ValueError:
                    send_msg(conn, {"id": None, "error": {"type": "BadRequest", "message": "invalid JSON"}})
                    continue
                send_msg(conn, self.dispatch(request))

    def dispatch(self, request):
        rid = request.get("id")
        fn = self.methods.get(request.get("method"))
        if fn is None:
            return {"id": rid, "error": {"type": "NoSuchMethod", "message": str(request.get("method"))}}
        try:
            result = fn(*request.get("params", []), **request.get("kwargs", {}))
            json.dumps(result)                                            # fail here if it cannot be sent
            return {"id": rid, "result": result}
        except Exception as e:                                            # the error travels to the client
            return {"id": rid, "error": {"type": type(e).__name__, "message": str(e)}}


# ---------- client ----------
class Client:
    def __init__(self, host, port, timeout=5.0):
        self.addr, self.timeout = (host, port), timeout
        self.sock, self.next_id, self.lock = None, 1, threading.Lock()

    def call(self, method, *params, **kwargs):
        with self.lock:                                                   # one call at a time per client
            if self.sock is None:
                self.sock = socket.create_connection(self.addr, timeout=self.timeout)
            rid, self.next_id = self.next_id, self.next_id + 1
            try:
                send_msg(self.sock, {"id": rid, "method": method, "params": list(params), "kwargs": kwargs})
                reply = recv_msg(self.sock)
            except socket.timeout:
                self.close()                                              # a late answer would confuse us
                raise RpcTimeout(f"{method} took longer than {self.timeout} s") from None
            except (ConnectionError, OSError):
                self.close()
                raise
        if reply.get("id") != rid and reply.get("id") is not None:
            raise RpcError("ProtocolError", "answer to a different request")
        if "error" in reply:
            raise RpcError(reply["error"]["type"], reply["error"]["message"])
        return reply["result"]

    def __getattr__(self, name):                                          # client.add(2, 3) -> call("add", 2, 3)
        if name.startswith("_"):
            raise AttributeError(name)
        return lambda *params, **kwargs: self.call(name, *params, **kwargs)

    def close(self):
        if self.sock:
            self.sock.close()
            self.sock = None
