import struct

MY_MAC = "02:00:00:00:00:02"
MY_IP = "10.0.0.2"


# ---------- helpers ----------
def checksum(data: bytes) -> int:
    if len(data) % 2:
        data += b"\0"
    total = sum(struct.unpack(f"!{len(data) // 2}H", data))
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return ~total & 0xFFFF


def mac_bytes(s): return bytes(int(x, 16) for x in s.split(":"))
def ip_bytes(s): return bytes(int(x) for x in s.split("."))
def mac_str(b): return ":".join(f"{x:02x}" for x in b)
def ip_str(b): return ".".join(str(x) for x in b)


# ---------- Ethernet ----------
def build_eth(dst, src, ethertype, payload):
    return mac_bytes(dst) + mac_bytes(src) + struct.pack("!H", ethertype) + payload


def parse_eth(frame):
    dst, src, ethertype = struct.unpack("!6s6sH", frame[:14])
    return {"dst": mac_str(dst), "src": mac_str(src), "type": ethertype, "payload": frame[14:]}


# ---------- IPv4 ----------
def build_ip(src, dst, proto, payload):
    header = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(payload), 0, 0, 64,
                         proto, 0, ip_bytes(src), ip_bytes(dst))
    header = header[:10] + struct.pack("!H", checksum(header)) + header[12:]
    return header + payload


def parse_ip(packet):
    ver_ihl, _, total, _, _, ttl, proto, _, src, dst = struct.unpack("!BBHHHBBH4s4s", packet[:20])
    ihl = (ver_ihl & 0xF) * 4
    return {"src": ip_str(src), "dst": ip_str(dst), "proto": proto, "ttl": ttl,
            "ok": checksum(packet[:ihl]) == 0, "payload": packet[ihl:total]}


# ---------- ICMP ----------
def build_icmp(kind, ident, seq, data=b"hello"):
    msg = struct.pack("!BBHHH", kind, 0, 0, ident, seq) + data
    return msg[:2] + struct.pack("!H", checksum(msg)) + msg[4:]


def parse_icmp(msg):
    kind, _, _, ident, seq = struct.unpack("!BBHHH", msg[:8])
    return {"type": kind, "id": ident, "seq": seq, "data": msg[8:], "ok": checksum(msg) == 0}


# ---------- the stack ----------
def handle(frame):
    """Take one Ethernet frame. Return a reply frame, or None to ignore it."""
    eth = parse_eth(frame)
    if eth["type"] != 0x0800:
        return None
    pkt = parse_ip(eth["payload"])
    if not pkt["ok"] or pkt["dst"] != MY_IP or pkt["proto"] != 1:
        return None
    icmp = parse_icmp(pkt["payload"])
    if not icmp["ok"] or icmp["type"] != 8:
        return None
    reply = build_icmp(0, icmp["id"], icmp["seq"], icmp["data"])
    return build_eth(eth["src"], MY_MAC, 0x0800, build_ip(MY_IP, pkt["src"], 1, reply))
