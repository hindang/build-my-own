from rpc import Server

server = Server(port=5000)


@server.register
def add(a, b):
    return a + b


@server.register
def shout(text):
    return text.upper() + "!"


@server.register
def divide(a, b):
    return a / b


print(f"calculator service listening on {server.host}:{server.port}  (Ctrl+C to stop)")
server.serve_forever()
