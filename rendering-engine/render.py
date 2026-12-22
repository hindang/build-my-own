import math
import struct
import zlib

BG = (20, 20, 30)


class Canvas:
    def __init__(self, w, h, bg=BG):
        self.w, self.h, self.bg = w, h, bg
        self.pix = [bg] * (w * h)                 # color of every pixel
        self.depth = [float("inf")] * (w * h)     # z-buffer: distance of the nearest thing drawn

    def triangle(self, v0, v1, v2):
        """Fill a triangle. Each vertex is (x, y, z, (r, g, b))."""
        (x0, y0, z0, c0), (x1, y1, z1, c1), (x2, y2, z2, c2) = v0, v1, v2
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if area == 0:
            return
        minx = max(0, math.floor(min(x0, x1, x2)))
        maxx = min(self.w - 1, math.ceil(max(x0, x1, x2)))
        miny = max(0, math.floor(min(y0, y1, y2)))
        maxy = min(self.h - 1, math.ceil(max(y0, y1, y2)))
        for y in range(miny, maxy + 1):
            for x in range(minx, maxx + 1):
                px, py = x + 0.5, y + 0.5
                # barycentric weights: how close the pixel is to each vertex
                w0 = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) / area
                w1 = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) / area
                w2 = 1 - w0 - w1
                if w0 < 0 or w1 < 0 or w2 < 0:
                    continue                      # the pixel is outside the triangle
                z = w0 * z0 + w1 * z1 + w2 * z2
                i = y * self.w + x
                if z < self.depth[i]:             # nearer than what is already there
                    self.depth[i] = z
                    self.pix[i] = tuple(round(w0 * a + w1 * b + w2 * c)
                                        for a, b, c in zip(c0, c1, c2))

    def save_png(self, path):
        raw = b"".join(b"\0" + bytes(c for p in self.pix[y * self.w:(y + 1) * self.w] for c in p)
                       for y in range(self.h))

        def chunk(tag, data):
            body = tag + data
            return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(raw))
               + chunk(b"IEND", b""))
        with open(path, "wb") as f:
            f.write(png)

    def ascii(self, cols=72):
        """A text preview, so you can see the image in the terminal."""
        sx = self.w / cols
        sy = sx * 2                               # characters are about twice as tall as wide
        shades = " .:-=+*#%@"
        lines = []
        for row in range(int(self.h / sy)):
            line = ""
            for col in range(cols):
                r, g, b = self.pix[int((row + 0.5) * sy) * self.w + int((col + 0.5) * sx)]
                line += shades[min(9, int((0.3 * r + 0.6 * g + 0.1 * b) / 256 * 10))]
            lines.append(line)
        return "\n".join(lines)


# ---------- 3D ----------
CUBE = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
        (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
FACES = [((0, 1, 2, 3), (0, 0, -1), (220, 60, 60)),
         ((4, 5, 6, 7), (0, 0, 1), (60, 220, 60)),
         ((0, 1, 5, 4), (0, -1, 0), (60, 60, 220)),
         ((3, 2, 6, 7), (0, 1, 0), (220, 220, 60)),
         ((0, 3, 7, 4), (-1, 0, 0), (60, 220, 220)),
         ((1, 2, 6, 5), (1, 0, 0), (220, 60, 220))]
LIGHT = (-0.4, 0.6, -0.7)


def rotate(p, ax, ay):
    x, y, z = p
    x, z = x * math.cos(ay) + z * math.sin(ay), -x * math.sin(ay) + z * math.cos(ay)
    y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
    return x, y, z


def draw_cube(canvas, ax, ay, distance=4.0):
    focal = canvas.w * 0.85
    norm = math.sqrt(sum(c * c for c in LIGHT))
    light = tuple(c / norm for c in LIGHT)
    pts = []
    for v in CUBE:
        x, y, z = rotate(v, ax, ay)
        z += distance                                         # push the cube away from the camera
        pts.append((canvas.w / 2 + focal * x / z, canvas.h / 2 - focal * y / z, z))   # perspective
    for quad, normal, color in FACES:
        n = rotate(normal, ax, ay)
        shade = 0.25 + 0.75 * max(0, sum(a * b for a, b in zip(n, light)))   # simple lighting
        c = tuple(int(k * shade) for k in color)
        a, b, cc, d = (pts[i] for i in quad)
        canvas.triangle((*a, c), (*b, c), (*cc, c))
        canvas.triangle((*a, c), (*cc, c), (*d, c))
