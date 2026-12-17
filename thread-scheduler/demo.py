from scheduler import Scheduler, Sleep


def worker(name, steps):
    for i in range(1, steps + 1):
        print(f"  {name}: step {i}/{steps}")
        yield                      # give the CPU back


def sleeper(name):
    print(f"  {name}: going to sleep for 5 ticks")
    yield Sleep(5)
    print(f"  {name}: woke up")
    yield


s = Scheduler()
s.spawn("A", worker("A", 3))
s.spawn("B", worker("B", 2))
s.spawn("C", sleeper("C"))
s.run()

order = [name for _, name in s.trace]
print("order:", "".join(order))
assert order == list("ABCABABACC")   # round-robin, C sleeps then wakes last
assert s.time == 10
print("PASS")
