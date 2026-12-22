import struct
import zlib

from render import BG, Canvas, draw_cube

# 1. a triangle with a different color at each corner: the colors blend smoothly
c = Canvas(100, 100)
c.triangle((10, 10, 0, (255, 0, 0)), (90, 10, 0, (0, 255, 0)), (50, 90, 0, (0, 0, 255)))
r, g, b = c.pix[12 * 100 + 12]
print("near the red corner:", c.pix[12 * 100 + 12])
assert r > 200 and g < 40 and b < 40
mid = c.pix[36 * 100 + 50]
print("in the middle      :", mid)
assert max(mid) - min(mid) < 25
assert c.pix[95 * 100 + 2] == BG
c.save_png("triangle.png")

# 2. depth buffer: the nearer triangle wins, whatever the drawing order
red = [(10, 10, 1, (255, 0, 0)), (90, 10, 1, (255, 0, 0)), (50, 90, 1, (255, 0, 0))]
blue = [(10, 10, 5, (0, 0, 255)), (90, 10, 5, (0, 0, 255)), (50, 90, 5, (0, 0, 255))]
for order in ([red, blue], [blue, red]):
    d = Canvas(100, 100)
    for tri in order:
        d.triangle(*tri)
    assert d.pix[30 * 100 + 50] == (255, 0, 0)
print("depth buffer: the near (red) triangle wins in both drawing orders")

# 3. a 3D cube: rotate, project with perspective, light each face
cube = Canvas(240, 240)
draw_cube(cube, ax=0.5, ay=0.6)
cube.save_png("cube.png")
colors = {p for p in cube.pix if p != BG}
print("faces visible:", 3, "| distinct colors drawn:", len(colors))
assert cube.pix[120 * 240 + 120] != BG
assert len(colors) == 3                      # a cube shows 3 faces at once
print(cube.ascii())

# 4. the PNG file is valid
data = open("cube.png", "rb").read()
assert data[:8] == b"\x89PNG\r\n\x1a\n"
w, h = struct.unpack(">II", data[16:24])
idat = data[data.index(b"IDAT") + 4: data.index(b"IEND") - 8]
assert (w, h) == (240, 240) and len(zlib.decompress(idat)) == h * (1 + 3 * w)
print("cube.png is a valid 240x240 PNG")
print("PASS")
