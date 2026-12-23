import math
import struct
import zlib


class Ball:
    def __init__(self, x, y, r, vx=0.0, vy=0.0, mass=None):
        self.x, self.y, self.r = x, y, r
        self.vx, self.vy = vx, vy
        self.m = mass if mass is not None else math.pi * r * r    # heavier when bigger
        self.inv_m = 1 / self.m

    def energy(self, g=0.0):
        return 0.5 * self.m * (self.vx ** 2 + self.vy ** 2) + self.m * g * self.y


class World:
    def __init__(self, width, height, gravity=9.8, restitution=0.8):
        self.w, self.h = width, height          # the box: x in [0, w], y in [0, h], y points up
        self.g = gravity
        self.e = restitution                    # 1 = perfect bounce, 0 = no bounce
        self.balls = []

    def add(self, *args, **kw):
        ball = Ball(*args, **kw)
        self.balls.append(ball)
        return ball

    # ----- one time step -----
    def step(self, dt, substeps=4):
        h = dt / substeps
        for _ in range(substeps):
            for b in self.balls:
                b.vy -= self.g * h              # gravity changes the speed
                b.x += b.vx * h                 # the speed changes the position
                b.y += b.vy * h
                self.walls(b)
            for _ in range(3):                  # a few passes settle stacks of balls
                for i, a in enumerate(self.balls):
                    for b in self.balls[i + 1:]:
                        self.collide(a, b)
                for b in self.balls:
                    self.walls(b)

    def walls(self, b):
        if b.x - b.r < 0:
            b.x = b.r
            b.vx = abs(b.vx) * self.e
        if b.x + b.r > self.w:
            b.x = self.w - b.r
            b.vx = -abs(b.vx) * self.e
        if b.y - b.r < 0:
            b.y = b.r
            b.vy = abs(b.vy) * self.e if abs(b.vy) > 0.5 else 0.0   # tiny bounces stop
        if b.y + b.r > self.h:
            b.y = self.h - b.r
            b.vy = -abs(b.vy) * self.e

    def collide(self, a, b):
        dx, dy = b.x - a.x, b.y - a.y
        dist = math.hypot(dx, dy)
        touching = a.r + b.r
        if dist >= touching:
            return
        nx, ny = (dx / dist, dy / dist) if dist else (1.0, 0.0)    # direction from a to b
        total = a.inv_m + b.inv_m
        push = touching - dist                                      # 1. push them apart
        a.x -= nx * push * a.inv_m / total
        a.y -= ny * push * a.inv_m / total
        b.x += nx * push * b.inv_m / total
        b.y += ny * push * b.inv_m / total
        approach = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny          # 2. bounce them
        if approach < 0:                                            # only if moving together
            j = -(1 + self.e) * approach / total                    # the impulse
            a.vx -= j * a.inv_m * nx
            a.vy -= j * a.inv_m * ny
            b.vx += j * b.inv_m * nx
            b.vy += j * b.inv_m * ny

    def kinetic(self):
        return sum(0.5 * b.m * (b.vx ** 2 + b.vy ** 2) for b in self.balls)


# ---------- picture ----------
COLORS = [(230, 80, 80), (80, 200, 120), (90, 140, 240), (240, 200, 70), (200, 100, 220), (80, 210, 220)]


def render(world, path, scale=12, trails=None):
    w, h = int(world.w * scale), int(world.h * scale)
    pix = [(20, 20, 30)] * (w * h)

    def dot(cx, cy, r, color):                  # world units -> pixels (flip y: image y points down)
        px, py, pr = cx * scale, (world.h - cy) * scale, r * scale
        for y in range(max(0, int(py - pr)), min(h, int(py + pr) + 1)):
            for x in range(max(0, int(px - pr)), min(w, int(px + pr) + 1)):
                if (x + 0.5 - px) ** 2 + (y + 0.5 - py) ** 2 <= pr * pr:
                    pix[y * w + x] = color

    for x, y in (trails or []):
        dot(x, y, 0.12, (150, 150, 170))
    for i, b in enumerate(world.balls):
        dot(b.x, b.y, b.r, COLORS[i % len(COLORS)])
    raw = b"".join(b"\0" + bytes(c for p in pix[y * w:(y + 1) * w] for c in p) for y in range(h))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))

