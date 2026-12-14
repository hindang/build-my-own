from stack import *

# a ping from 10.0.0.1 to my stack at 10.0.0.2
request = build_eth(MY_MAC, "02:00:00:00:00:01", 0x0800,
                    build_ip("10.0.0.1", MY_IP, 1, build_icmp(8, 1, 1, b"hello")))
print("request:", request.hex())

reply = handle(request)
eth = parse_eth(reply)
pkt = parse_ip(eth["payload"])
icmp = parse_icmp(pkt["payload"])
print(f"reply from {pkt['src']} to {pkt['dst']}, icmp type={icmp['type']} (0 = echo reply)")
assert icmp["type"] == 0 and pkt["ok"] and icmp["ok"]
print("ping answered: PASS")

# a corrupted packet must be ignored
bad = bytearray(request)
bad[-1] ^= 0xFF
assert handle(bytes(bad)) is None
print("corrupted packet ignored: PASS")

