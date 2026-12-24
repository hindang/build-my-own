import hashlib

from raytracer import Scene, Sphere, Vec, default_scene, reflect, render, save_png

# 1. ray-sphere math: a ray straight at a sphere of radius 1 centered 5 away hits at distance 4
ball = Sphere(Vec(0, 0, 5), 1, Vec(1, 0, 0))
t = ball.hit(Vec(0, 0, 0), Vec(0, 0, 1))
print("1. ray hits the sphere at distance", t)
assert abs(t - 4) < 1e-9
assert ball.hit(Vec(0, 0, 0), Vec(0, 1, 0)) is None            # a ray going up misses it
assert abs(ball.hit(Vec(0, 0, 5), Vec(0, 0, 1)) - 1) < 1e-9    # from the center: exits after one radius
assert ball.hit(Vec(0, 0, 8), Vec(0, 0, 1)) is None            # the sphere is behind the ray
print("   misses, inside and behind are handled")

# 2. reflection: a ray going down-right bounces up-right off a flat floor
r = reflect(Vec(1, -1, 0), Vec(0, 1, 0))
print("2. reflection:", (r.x, r.y, r.z))
assert (r.x, r.y, r.z) == (1, 1, 0)

# 3. shadows
scene = default_scene()
light = scene.lights[0][0]
center = Vec(0, 0, 3)                                  # the red sphere
away = center - light                                  # the shadow falls on the floor behind it
in_shadow = center + away * (1 / 6)                    # where that line reaches the floor (y = -1)
lit_spot = Vec(6, -1, 0)
for name, p in (("behind the red sphere", in_shadow), ("far from every sphere ", lit_spot)):
    to_light = light - p
    dist = to_light.length()
    dark = scene.shadowed(p + Vec(0, 1, 0) * 1e-4, to_light * (1 / dist), dist)
    print(f"3. floor {name}: {'in shadow' if dark else 'lit'}")
    assert dark == (p is in_shadow)

# 4. render the picture
rows = render(scene, 480, 300)
save_png(rows, "scene.png")
print("4. rendered scene.png (480x300)")
assert len(rows) == 300 and len(rows[0]) == 480
assert rows[0][0] != rows[299][240]                    # the sky differs from the floor
assert rows[180][240] != rows[10][240]                 # the red sphere is in the middle of the picture

# 5. the same scene gives the same image
small_a, small_b = render(scene, 120, 75), render(scene, 120, 75)
assert hashlib.md5(repr(small_a).encode()).hexdigest() == hashlib.md5(repr(small_b).encode()).hexdigest()
print("5. rendering twice gives identical images")
print("PASS")
