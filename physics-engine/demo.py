import math

from physics import World, render

# 1. free fall: after 1 second a ball has fallen 1/2 * g * t^2 = 4.9 m
w = World(100, 200, gravity=9.8)
ball = w.add(50, 150, 1)
for _ in range(1000):
    w.step(0.001, substeps=1)
fallen = 150 - ball.y
print(f"1. free fall: fell {fallen:.3f} m in 1 s (physics says 4.9)")
assert abs(fallen - 4.9) < 0.01

# 2. head-on collision between equal balls: they swap speeds
w = World(100, 100, gravity=0, restitution=1.0)
a, b = w.add(20, 50, 2, vx=5), w.add(40, 50, 2)
for _ in range(400):
    w.step(0.01)
print(f"2. equal masses: speeds after = {a.vx:.2f} and {b.vx:.2f} (they swapped 5 and 0)")
assert abs(a.vx) < 1e-9 and abs(b.vx - 5) < 1e-9

# 3. momentum is conserved when the masses are different
w = World(1000, 100, gravity=0, restitution=1.0)
a, b = w.add(20, 50, 2, vx=6, mass=1), w.add(60, 50, 2, vx=-1, mass=3)
before = a.m * a.vx + b.m * b.vx
for _ in range(600):
    w.step(0.01)
after = a.m * a.vx + b.m * b.vx
print(f"3. momentum before = {before:.3f}, after = {after:.3f}")
print(f"   speeds after = {a.vx:.2f} and {b.vx:.2f} (physics says -4.50 and 2.50)")
assert abs(before - after) < 1e-9
assert abs(a.vx + 4.5) < 1e-9 and abs(b.vx - 2.5) < 1e-9

# 4. perfect bounces lose no energy (5 balls, 20000 steps)
w = World(30, 30, gravity=0, restitution=1.0)
for i in range(5):
    w.add(5 + 4 * i, 6 + 3 * i, 1.2, vx=3 - i, vy=2 + i)
start = w.kinetic()
for _ in range(20000):
    w.step(0.005)
print(f"4. energy: start = {start:.4f}, end = {w.kinetic():.4f}")
assert abs(w.kinetic() - start) / start < 1e-9

# 5. a ball dropped from 10 m with e = 0.8 rebounds to e^2 * 10 = 6.4 m
w = World(50, 100, gravity=9.8, restitution=0.8)
ball = w.add(25, 11, 1)                           # its bottom is at 10 m
hit, top = False, 0.0
for step in range(6000):
    before = ball.vy
    w.step(0.002)
    if before < 0 < ball.vy:                      # the speed flipped: the first bounce
        hit = True
    if hit and before > 0 and ball.vy < 0:        # the speed flipped again: the top of the rebound
        break
    if hit:
        top = max(top, ball.y - 1)
print(f"5. first rebound reached {top:.2f} m (expected 6.40)")
assert abs(top - 6.4) < 0.1

# 6. a box of balls falls, bounces and settles into a pile
w = World(20, 30, gravity=9.8, restitution=0.4)
for i in range(15):
    w.add(3 + (i % 5) * 3.2 + (i // 5) * 0.4, 8 + (i // 5) * 4 + (i % 2) * 0.5, 1.4)
for _ in range(1500):
    w.step(1 / 120)
fastest = max(math.hypot(b.vx, b.vy) for b in w.balls)
deepest = max(a.r + b.r - math.hypot(a.x - b.x, a.y - b.y)
              for i, a in enumerate(w.balls) for b in w.balls[i + 1:])
print(f"6. pile: fastest ball = {fastest:.3f}, deepest overlap = {deepest:.3f}")
assert fastest < 0.5 and deepest < 0.15 * 1.4
assert all(b.y >= b.r - 1e-9 and 0 <= b.x <= w.w for b in w.balls)

render(w, "pile.png")

# the picture of the bounces: the same ball, moving sideways, drawn every 0.06 s
w3 = World(50, 12, gravity=9.8, restitution=0.8)
runner = w3.add(3, 11, 1, vx=6)
arcs = []
for step in range(3500):
    w3.step(0.002)
    if step % 30 == 0:
        arcs.append((runner.x, runner.y))
render(w3, "bounce.png", scale=14, trails=arcs)
print("saved pile.png and bounce.png")
print("PASS")
