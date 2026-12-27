import random
import time

from jit import Function, assemble, evaluate, fold, parse, wrap

# 1. the machine code for  x*y + 1
f = Function("x*y + 1", threshold=1)
f(2, 3)                                   # the first call compiles it
print("1. machine code generated for  x*y + 1:")
print(f.listing())
print(f"   {len(f.asm.code)} bytes: {bytes(f.asm.code).hex(' ')}")
assert f(6, 7) == 43 and f(-4, 5) == -19

# 2. constants are computed at compile time
before, after = len(assemble(parse("2*3*x + 4*5")).code), len(assemble(fold(parse("2*3*x + 4*5"))).code)
print(f"2. constant folding: 2*3*x + 4*5 -> {before} bytes without, {after} bytes with")
assert after < before and Function("2*3 + 4*5", threshold=1)(0, 0) == 26

# 3. wrap-around like a real CPU (64-bit)
big = Function("9223372036854775807 + x", threshold=1)
print("3. 9223372036854775807 + 1 =", big(1))
assert big(1) == -9223372036854775808

# 4. tiers: interpreted at first, compiled once it is called often
h = Function("x*x - 3*y", threshold=3)
modes = []
for i in range(5):
    modes.append("native" if h.native else "interpreted")
    h(i, 2)
print("4. calls:", modes)
assert modes == ["interpreted", "interpreted", "interpreted", "native", "native"]


# 5. random testing: the machine code must give the same answer as the interpreter
def random_tree(rng, depth):
    if depth == 0 or rng.random() < 0.25:
        return rng.choice([("num", wrap(rng.randint(-10 ** 6, 10 ** 6))), ("var", "x"), ("var", "y")])
    if rng.random() < 0.15:
        return ("neg", random_tree(rng, depth - 1))
    return (rng.choice(["add", "sub", "mul"]), random_tree(rng, depth - 1), random_tree(rng, depth - 1))


def to_source(t):
    k = t[0]
    if k == "num":
        return f"(0-{-t[1]})" if t[1] < 0 else str(t[1])
    if k == "var":
        return t[1]
    if k == "neg":
        return f"(-{to_source(t[1])})"
    return f"({to_source(t[1])} {'+-*'[['add', 'sub', 'mul'].index(k)]} {to_source(t[2])})"


rng = random.Random(1)
checks = 0
for _ in range(300):
    source = to_source(random_tree(rng, 5))
    fn = Function(source, threshold=1)
    fn(1, 1)                                               # compile
    for _ in range(10):
        x = rng.choice([0, 1, -1, rng.randint(-10 ** 9, 10 ** 9), rng.randint(-2 ** 62, 2 ** 62)])
        y = rng.choice([0, 1, -1, rng.randint(-10 ** 9, 10 ** 9), rng.randint(-2 ** 62, 2 ** 62)])
        assert fn(x, y) == evaluate(parse(source), wrap(x), wrap(y)), (source, x, y)
        checks += 1
    fn.native.free()
print(f"5. random test: 300 random programs, {checks} inputs, machine code == interpreter")

# 6. errors
for bad in ["x +", "2 $ 3", "(x"]:
    try:
        Function(bad)
        raise AssertionError("should fail")
    except SyntaxError as e:
        print(f"6. error test: {bad!r} -> {e}")

# 7. speed
source = "x*x*x + 2*x*y - 7*y + 1"
interpreted, compiled = Function(source, threshold=10 ** 9), Function(source, threshold=1)
compiled(1, 1)
N = 100_000
t0 = time.perf_counter()
for i in range(N):
    interpreted(i, 3)
t1 = time.perf_counter()
for i in range(N):
    compiled(i, 3)
t2 = time.perf_counter()
speedup = (t1 - t0) / (t2 - t1)
print(f"7. {N} calls: interpreted {t1 - t0:.2f} s, machine code {t2 - t1:.2f} s -> {speedup:.1f}x faster")
assert speedup > 1.5
print("PASS")
