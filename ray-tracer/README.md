# ray-tracer: a ray tracer in Python

A small ray tracer built from scratch, with no dependencies. For every pixel it shoots a ray into a 3D scene and works out the color, with lighting, shadows and mirror reflections. I wrote it to understand how realistic images are rendered.

![scene](scene.png)

## How it works

- **Primary rays:** one ray per pixel, from the camera into the scene.
- **Intersection:** ray-sphere (a quadratic equation) and ray-plane (a linear equation); the nearest hit wins.
- **Lighting:** ambient, diffuse (angle to the light) and specular (shiny highlight).
- **Shadows:** a second ray from the hit point toward each light; if something blocks it, the light is skipped.
- **Reflections:** mirror surfaces trace a bounced ray, recursively up to 3 times.
- **Tests:** the intersection math, reflection direction, shadows, and a repeatable image.

## Run

```bash
python3 demo.py
```

## Next

Refraction (glass), soft shadows, anti-aliasing, triangles and meshes, and a faster version with bounding boxes.
