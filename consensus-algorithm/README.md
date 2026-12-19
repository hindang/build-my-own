# consensus-algorithm: a Raft-style consensus algorithm in Python

A small consensus algorithm built from scratch, with no dependencies, running in a deterministic simulator (no real network, no real clock). Nodes agree on one ordered log even when nodes crash or the network splits. I wrote it to understand how distributed systems reach agreement.

## How it works

- **Terms and elections:** a node that hears no leader becomes a candidate and asks for votes. Each node votes once per term, and a majority wins.
- **Safe voting:** a node only votes for a candidate whose log is at least as up to date as its own.
- **Commit:** the leader sends its log to the followers. An entry is committed once a majority holds it.
- **Step down:** a node that sees a higher term becomes a follower, so a stale leader is replaced and its uncommitted entries are overwritten.
- The simulator can crash and recover nodes and split the network into groups.

## Run

```bash
python3 demo.py
```

## Next

Send only the missing entries instead of the whole log, snapshots, membership changes, and real sockets (reuse the distributed-system project).
