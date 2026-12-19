from consensus import Cluster, LEADER, FOLLOWER

c = Cluster(n=3, seed=1)

print("1. start: nodes elect one leader")
c.run(60)
leader = c.leader()
c.show()
assert sum(n.state == LEADER for n in c.nodes) == 1
first_term = leader.term

print("2. client writes x=1 through the leader: committed on a majority")
assert leader.propose("x=1")
c.run(20)
c.show()
assert all(n.commit == 1 for n in c.nodes)

print(f"3. leader {leader.id} crashes: the others elect a new leader in a higher term")
c.crash(leader.id)
c.run(60)
new = c.leader()
assert new and new.id != leader.id and new.term > first_term
assert new.propose("x=2")
c.run(20)
c.show()
assert [n.commit for n in c.nodes if n.id not in c.down] == [2, 2]

print(f"4. node {leader.id} comes back: it steps down and catches up")
c.recover(leader.id)
c.run(30)
c.show()
old = c.nodes[leader.id]
assert old.state == FOLLOWER and old.commit == 2 and old.term == new.term

print("5. network split: the old leader is alone in a minority and cannot commit")
stale = c.leader()
others = [i for i in range(3) if i != stale.id]
c.partition([stale.id], others)
assert stale.propose("lost=1")          # accepted locally, but...
c.run(60)
majority_leader = max((c.nodes[i] for i in others), key=lambda n: (n.state == LEADER, n.term))
assert majority_leader.state == LEADER and majority_leader.term > stale.term
assert majority_leader.propose("y=1")
c.run(20)
c.show()
assert stale.commit == 2                # the minority never committed "lost=1"
assert majority_leader.commit == 3

print("6. network heals: the stale leader steps down, its uncommitted entry is dropped")
c.heal()
c.run(30)
c.show()
logs = [n.log for n in c.nodes]
assert logs[0] == logs[1] == logs[2]
assert all(n.commit == 3 for n in c.nodes)
assert "lost=1" not in [v for _, v in logs[0]]

print("7. no majority, no commit: both followers of the leader crash")
l = c.leader()
for n in c.nodes:
    if n.id != l.id:
        c.crash(n.id)
c.run(60)
c.nodes[l.id].propose("z=1")
c.run(40)
print(f"   survivor {l.id}: {c.nodes[l.id].state}, commit={c.nodes[l.id].commit}")
assert c.nodes[l.id].commit == 3        # z=1 is never committed
print("PASS")
