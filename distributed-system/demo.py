from node import Node, rpc

CLUSTER = [5001, 5002, 5003]
nodes = {p: Node(p, CLUSTER) for p in CLUSTER}
for n in nodes.values():
    n.start()


def put(port, key, value):
    return rpc(port, {"cmd": "put", "key": key, "value": value})


def get(port, key):
    return rpc(port, {"cmd": "get", "key": key})["value"]


print("1. write on node 5001, read from every node")
print("   put:", put(5001, "city", "Khouribga"))
for p in CLUSTER:
    print(f"   node {p} says:", get(p, "city"))
    assert get(p, "city") == "Khouribga"

print("2. node 5003 crashes")
nodes[5003].stop()
result = put(5001, "lang", "python")
print("   put:", result)
assert result["acks"] == 2
alive = rpc(5001, {"cmd": "alive"})["alive"]
print("   node 5001 sees alive peers:", alive)
assert alive == [5002]

print("3. node 5003 restarts and catches up")
nodes[5003] = Node(5003, CLUSTER)
nodes[5003].start()
print("   node 5003 says lang =", get(5003, "lang"))
assert get(5003, "lang") == "python"

print("4. conflict: two nodes write the same key, the newest write wins")
put(5001, "color", "red")
put(5002, "color", "blue")
for p in CLUSTER:
    assert get(p, "color") == "blue"
print("   all nodes agree: blue")
print("PASS")
