# tcpip-stack: a mini TCP/IP stack in Python

A tiny network stack built from scratch, with no dependencies. It builds and parses Ethernet, IPv4 and ICMP packets, verifies checksums, and answers a ping. I wrote it to understand how the network layers fit together.

## How it works

- Each layer is parsed with `struct`: Ethernet, then IPv4, then ICMP.
- The Internet checksum is verified on every packet, and corrupted ones are dropped.
- `handle(frame)` takes one Ethernet frame and returns the reply frame.

## Run

```bash
python3 demo.py
```

## Next

ARP, UDP, TCP handshake, live traffic through a TAP device.
