import random

FOLLOWER, CANDIDATE, LEADER = "follower", "candidate", "leader"


class Node:
    def __init__(self, nid, n, seed):
        self.id, self.n = nid, n
        self.rng = random.Random(seed)
        self.peers = [p for p in range(n) if p != nid]
        # state that survives a crash
        self.term = 0
        self.voted_for = None
        self.log = []                      # list of (term, value)
        # state that is reset on restart
        self.restart()
        self.outbox = []

    def restart(self):
        self.state = FOLLOWER
        self.votes = set()
        self.match = {}                    # leader only: peer -> entries it has
        self.commit = 0                    # number of committed entries
        self.timer = self.rng.randint(10, 20)
        self.beat = 0

    def send(self, to, **msg):
        self.outbox.append({"from": self.id, "to": to, "term": self.term, **msg})

    # ----- time -----
    def tick(self):
        if self.state == LEADER:
            self.beat -= 1
            if self.beat <= 0:
                self.broadcast_append()
            return
        self.timer -= 1
        if self.timer <= 0:
            self.start_election()

    def start_election(self):
        self.term += 1
        self.state = CANDIDATE
        self.voted_for = self.id
        self.votes = {self.id}
        self.timer = self.rng.randint(10, 20)
        last_term = self.log[-1][0] if self.log else 0
        for p in self.peers:
            self.send(p, type="vote_req", last_term=last_term, last_len=len(self.log))

    def broadcast_append(self):
        self.beat = 3
        for p in self.peers:
            self.send(p, type="append", log=list(self.log), commit=self.commit)

    # ----- messages -----
    def receive(self, m):
        if m["term"] > self.term:          # a newer term: step down
            self.term, self.voted_for, self.state = m["term"], None, FOLLOWER
        kind = m["type"]
        if kind == "vote_req":
            my_last = (self.log[-1][0] if self.log else 0, len(self.log))
            fresh = (m["last_term"], m["last_len"]) >= my_last
            ok = (m["term"] == self.term and fresh
                  and self.voted_for in (None, m["from"]))
            if ok:
                self.voted_for = m["from"]
                self.timer = self.rng.randint(10, 20)
            self.send(m["from"], type="vote", granted=ok)
        elif kind == "vote":
            if self.state == CANDIDATE and m["term"] == self.term and m["granted"]:
                self.votes.add(m["from"])
                if len(self.votes) > self.n // 2:
                    self.state = LEADER
                    self.match = {}
                    self.broadcast_append()
        elif kind == "append":
            if m["term"] < self.term:
                return
            self.state = FOLLOWER
            self.timer = self.rng.randint(10, 20)
            self.log = [tuple(e) for e in m["log"]]
            self.commit = min(m["commit"], len(self.log))
            self.send(m["from"], type="ack", length=len(self.log))
        elif kind == "ack":
            if self.state == LEADER and m["term"] == self.term:
                self.match[m["from"]] = m["length"]
                lens = sorted([len(self.log)] + [self.match.get(p, 0) for p in self.peers],
                              reverse=True)
                majority = lens[self.n // 2]       # held by a majority of nodes
                if majority > self.commit and self.log[majority - 1][0] == self.term:
                    self.commit = majority

    def propose(self, value):
        if self.state != LEADER:
            return False
        self.log.append((self.term, value))
        return True


class Cluster:
    def __init__(self, n=3, seed=1):
        self.nodes = [Node(i, n, seed * 100 + i) for i in range(n)]
        self.inflight, self.down, self.groups = [], set(), None

    def reachable(self, a, b):
        if a in self.down or b in self.down:
            return False
        return self.groups is None or any(a in g and b in g for g in self.groups)

    def run(self, ticks):
        for _ in range(ticks):
            batch, self.inflight = self.inflight, []
            for m in batch:
                if self.reachable(m["from"], m["to"]):
                    self.nodes[m["to"]].receive(m)
            for node in self.nodes:
                if node.id not in self.down:
                    node.tick()
            for node in self.nodes:
                self.inflight += node.outbox
                node.outbox = []

    def crash(self, i):
        self.down.add(i)

    def recover(self, i):
        self.down.discard(i)
        self.nodes[i].restart()

    def partition(self, *groups):
        self.groups = [set(g) for g in groups]

    def heal(self):
        self.groups = None

    def leader(self):
        up = [n for n in self.nodes if n.id not in self.down and n.state == LEADER]
        return max(up, key=lambda n: n.term) if up else None

    def show(self):
        for n in self.nodes:
            tag = "DOWN" if n.id in self.down else n.state
            print(f"   node {n.id}: {tag:9} term={n.term} log={[v for _, v in n.log]} commit={n.commit}")
