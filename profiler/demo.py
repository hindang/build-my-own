import os
import time

from prof import profile


def slow():
    time.sleep(0.03)


def fast():
    return sum(range(1000))


def work():
    for _ in range(3):
        slow()
    for _ in range(100):
        fast()


def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


def boom():
    raise ValueError("oops")


# 1. call counts and times
p = profile(work)
p.report()
assert p.get("work").calls == 1 and p.get("slow").calls == 3 and p.get("fast").calls == 100
assert p.get("time.sleep").calls == 3 and p.get("builtins.sum").calls == 100
assert p.get("slow").cum >= 0.088                       # 3 sleeps of 0.03 s
top = max(p.stats, key=lambda k: p.stats[k].self)
print("\n1. the hot spot is:", top)
assert top == "time.sleep"                              # the program mostly waits in sleep
assert p.get("work").cum >= p.get("slow").cum           # a parent includes its children...
assert p.get("work").self < p.get("slow").cum           # ...but its own (self) time does not

# 2. self time vs cumulative time
print(f"2. work: self = {p.get('work').self * 1000:.2f} ms, cumulative = {p.get('work').cum * 1000:.2f} ms")
assert p.get("slow").self < 0.01                        # slow() itself does nothing, sleep does the waiting

# 3. recursion is counted once, not double
start = time.perf_counter()
p = profile(fib, 15)
wall = time.perf_counter() - start
print(f"3. fib(15): {p.get('fib').calls} calls, cumulative {p.get('fib').cum * 1000:.1f} ms, wall {wall * 1000:.1f} ms")
assert p.get("fib").calls == 1973                       # the known number of calls for fib(15)
assert p.get("fib").cum <= wall                         # not 1973 times too big
assert sum(s.self for s in p.stats.values()) <= wall * 1.01

# 4. folded stacks (for flame graphs)
p = profile(work)
p.write_folded("profile.folded")
lines = open("profile.folded").read().splitlines()
print("4. folded stacks:", [l for l in lines if "sleep" in l])
assert any(l.startswith("work;slow;time.sleep ") for l in lines)
os.remove("profile.folded")

# 5. an exception does not break the profiler
try:
    profile(boom)
except ValueError:
    print("5. the exception went through, the profiler stopped cleanly")
p = profile(fast)
assert p.get("fast").calls == 1
print("PASS")
