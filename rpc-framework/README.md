# rpc-framework: a small RPC framework in Python

A small Remote Procedure Call framework built from scratch, with no dependencies. Functions registered on a server can be called from another program over TCP, like local functions. I wrote it to understand how gRPC and similar tools work.

## How it works

- **Framing:** every message is 4 bytes of length followed by JSON, so messages survive TCP splitting them into packets.
- **Registry:** `@server.register` stores functions by name. The server runs one thread per connection.
- **Proxy client:** `client.add(2, 3)` becomes a request for method `add` with parameters `[2, 3]`.
- **Errors:** an exception on the server comes back as an error and is raised again on the client as `RpcError`.
- **Timeouts:** a slow call raises `RpcTimeout`, and the client reconnects on its next call.
- **Built-in method:** `rpc.methods` lists what the server offers.

## Run

```bash
python3 demo.py                  # tests
python3 calc_server.py           # terminal 1
python3 calc_client.py           # terminal 2
```

## Next

Authentication tokens, streaming responses, many calls in flight on one connection, a binary format instead of JSON, and service discovery.
