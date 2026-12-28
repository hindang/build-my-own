import threading
import time

from rpc import Client, RpcError, RpcTimeout, Server

server = Server()                                   # port 0 = any free port

@server.register
def add(a, b):
    return a + b

@server.register
def greet(name, punctuation="."):
    return f"Hello {name}{punctuation}"

@server.register
def divide(a, b):
    return a / b

@server.register
def slow(seconds):
    time.sleep(seconds)
    return "done"

@server.register
def echo(value):
    return value

@server.register
def bad_result():
    return {1, 2, 3}                                # a set cannot be sent as JSON

server.start()
client = Client(server.host, server.port, timeout=2)

# 1. a remote call looks like a normal call
print("1. add(2, 3) =", client.add(2, 3), "| greet(name='Hind', punctuation='!') =", client.greet(name="Hind", punctuation="!"))
assert client.call("add", 40, 2) == 42 and client.add(2, 3) == 5
assert client.greet("Hind") == "Hello Hind."
assert client.echo({"a": [1, 2, {"b": None}]}) == {"a": [1, 2, {"b": None}]}

# 2. errors travel back, and the connection survives
try:
    client.divide(1, 0)
except RpcError as e:
    print("2. remote error:", e)
    assert e.type == "ZeroDivisionError" and e.remote_message == "division by zero"
assert client.add(1, 1) == 2

# 3. unknown method, and a result that cannot be sent
for call in (lambda: client.nothing(), lambda: client.bad_result()):
    try:
        call()
    except RpcError as e:
        print("3. error:", e)
assert client.add(5, 5) == 10

# 4. the server lists its methods
print("4. server methods:", client.call("rpc.methods"))
assert {"add", "greet", "divide", "slow", "echo"} <= set(client.call("rpc.methods"))

# 5. a big message is split into many network packets and arrives intact
big = "x" * 3_000_000
assert client.echo(big) == big
print("5. a 3 MB message arrived intact")

# 6. many clients at the same time
def worker():
    c = Client(server.host, server.port)
    for _ in range(5):
        assert c.slow(0.05) == "done"
    c.close()

start = time.perf_counter()
threads = [threading.Thread(target=worker) for _ in range(8)]
for t in threads: t.start()
for t in threads: t.join()
elapsed = time.perf_counter() - start
print(f"6. 8 clients x 5 calls of 0.05 s each took {elapsed:.2f} s (one after the other it would be 2.00 s)")
assert elapsed < 1.0

# 7. timeout, then the client reconnects by itself
slow_client = Client(server.host, server.port, timeout=0.1)
try:
    slow_client.slow(0.5)
except RpcTimeout as e:
    print("7. timeout:", e)
assert slow_client.add(1, 2) == 3
print("   the same client works again after the timeout")

# 8. the server stops
server.stop()
time.sleep(0.5)
try:
    Client(server.host, server.port, timeout=1).add(1, 2)
except OSError:
    print("8. after stop(), connecting fails")
print("PASS")
