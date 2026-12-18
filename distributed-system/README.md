# distributed-system: a replicated key-value store in Python

A small distributed system built from scratch, with no dependencies. Three nodes talk over TCP sockets and keep the same data. I wrote it to understand replication and failures.

## How it works

- **Replication:** the node that receives a write copies it to its peers and counts the acknowledgements.
- **Failure:** a dead node refuses connections, the write still succeeds with fewer acks, and `alive` lists the peers that answer.
- **Last write wins:** every write has a timestamp, and the newest one is kept.
- **Recovery:** a node that restarts asks its peers for their data and catches up.

## Run

```bash
python3 demo.py
```

Or run real separate nodes:

```bash
python3 node.py serve 5011 5011 5012 5013
python3 node.py put 5011 name hind
python3 node.py get 5013 name
```

## Next

Heartbeats, quorum reads and writes, vector clocks instead of timestamps, and leader election.
