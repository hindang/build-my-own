from rpc import Client, RpcError

calc = Client("127.0.0.1", 5000, timeout=3)

print("add(2, 3)     =", calc.add(2, 3))
print("shout('hello') =", calc.shout("hello"))
print("methods        =", calc.call("rpc.methods"))
try:
    calc.divide(1, 0)
except RpcError as e:
    print("divide(1, 0)   -> error from the server:", e)
