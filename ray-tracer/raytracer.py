import math
import struct
import zlib

EPS = 1e-4


class Vec:
    __slots__ = ("x", "y", "z")

    def __init__(self, x, y, z):
        self.x, self.y, self.z = x, y, z

    def __add__(s, o): return Vec(s.x + o.x, s.y + o.y, s.z + o.z)
    def __sub__(s, o): return Vec(s.x - o.x, s.y - o.y, s.z - o.z)
    def __mul__(s, k): return Vec(s.x * k, s.y * k, s.z * k)          # scale by a number
    def times(s, o): return Vec(s.x * o.x, s.y * o.y, s.z * o.z)      # mix two colors
    def dot(s, o): return s.x * o.x + s.y * o.y + s.z * o.z
    def length(s): return math.sqrt(s.dot(s))
    def unit(s): return s * (1 / s.length())
    def as_tuple(s): return (s.x, s.y, s.z)


def reflect(d, n):
    """Mirror the direction d around the surface normal n."""
    return d - n * (2 * d.dot(n))


# ---------- objects ----------
class Sphere:
    def __init__(self, center, radius, color, reflectivity=0.0, shininess=50, specular=0.6):
        self.c, self.r, self.color = center, radius, color
        self.reflectivity, self.shininess, self.specular = reflectivity, shininess, specular

    def hit(self, o, d):
        """Distance along the ray to the sphere, or None. d must be a unit vector."""
        oc = o - self.c
        b = 2 * oc.dot(d)
        c = oc.dot(oc) - self.r * self.r
        disc = b * b - 4 * c                    # the quadratic: t^2 + b*t + c = 0
        if disc < 0:
            return None
        root = math.sqrt(disc)
        for t in ((-b - root) / 2, (-b + root) / 2):
            if t > EPS:
                return t
        return None

    def normal(self, p):
        return (p - self.c).unit()

    def color_at(self, p):
        return self.color


class Floor:
    """The plane y = -1, painted like a chessboard."""
    reflectivity, shininess, specular = 0.15, 10, 0.1

    def hit(self, o, d):
        if abs(d.y) < 1e-9:
            return None
        t = (-1 - o.y) / d.y
        return t if t > EPS else None

    def normal(self, p):
        return Vec(0, 1, 0)

    def color_at(self, p):
        white = (math.floor(p.x) + math.floor(p.z)) % 2 == 0
        return Vec(0.9, 0.9, 0.9) if white else Vec(0.15, 0.15, 0.2)


# ---------- scene ----------
class Scene:
    def __init__(self, objects, lights):
        self.objects, self.lights = objects, lights      # lights = [(position, intensity)]

    def nearest(self, o, d):
        best_t, best = None, None
        for obj in self.objects:
            t = obj.hit(o, d)
            if t is not None and (best_t is None or t < best_t):
                best_t, best = t, obj
        return best_t, best

    def shadowed(self, point, light_dir, distance):
        """Is something between this point and the light?"""
        t, obj = self.nearest(point, light_dir)
        return obj is not None and t < distance


def sky(d):
    t = 0.5 * (d.y + 1)
    return Vec(1, 1, 1) * (1 - t) + Vec(0.45, 0.65, 1.0) * t


def trace(scene, o, d, depth=3):
    t, obj = scene.nearest(o, d)
    if obj is None:
        return sky(d)
    p = o + d * t
    n = obj.normal(p)
    base = obj.color_at(p)
    color = base * 0.12                                   # ambient light
    for pos, intensity in scene.lights:
        to_light = pos - p
        dist = to_light.length()
        l = to_light * (1 / dist)
        if scene.shadowed(p + n * EPS, l, dist):
            continue                                      # in shadow: no direct light
        color = color + base * (intensity * max(0.0, n.dot(l)))              # diffuse
        r = reflect(l * -1, n)
        spec = max(0.0, r.dot(d * -1)) ** obj.shininess                      # highlight
        color = color + Vec(1, 1, 1) * (intensity * obj.specular * spec)
    k = obj.reflectivity
    if depth > 0 and k > 0:                               # mirror: trace a new ray
        bounce = trace(scene, p + n * EPS, reflect(d, n).unit(), depth - 1)
        color = color * (1 - k) + bounce * k
    return color


# ---------- camera and image ----------
def render(scene, w, h, cam=Vec(0, 1, -5), fov=60):
    scale = math.tan(math.radians(fov) / 2)
    aspect = w / h
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            x = (2 * (i + 0.5) / w - 1) * aspect * scale
            y = (1 - 2 * (j + 0.5) / h) * scale
            c = trace(scene, cam, Vec(x, y, 1).unit())
            row.append(tuple(round(255 * min(1.0, max(0.0, v))) for v in c.as_tuple()))
        rows.append(row)
    return rows


def save_png(rows, path):
    h, w = len(rows), len(rows[0])
    raw = b"".join(b"\0" + bytes(c for px in row for c in px) for row in rows)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def default_scene():
    return Scene(
        objects=[Floor(),
                 Sphere(Vec(0, 0, 3), 1, Vec(0.85, 0.15, 0.15), reflectivity=0.25),
                 Sphere(Vec(-2.3, 0, 4.2), 1, Vec(0.9, 0.9, 0.95), reflectivity=0.85),
                 Sphere(Vec(1.9, -0.45, 2.2), 0.55, Vec(0.2, 0.75, 0.3), reflectivity=0.1)],
        lights=[(Vec(-5, 6, -2), 0.9), (Vec(5, 4, -1), 0.3)])
