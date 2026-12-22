# rendering-engine: a software renderer in Python

A small 3D renderer built from scratch, with no dependencies and no GPU. It draws triangles pixel by pixel and saves PNG images. I wrote it to understand what a graphics card does.

![cube](cube.png)

## How it works

- **Rasterizer:** for each pixel near a triangle, barycentric weights tell whether the pixel is inside and how to blend the corner colors.
- **Depth buffer:** the nearest surface wins at every pixel, whatever the drawing order.
- **3D pipeline:** rotate, move away from the camera, then divide by distance for perspective.
- **Lighting:** each face is shaded by the angle between its normal and the light.
- **PNG writer:** built with `struct` and `zlib`.

## Run

```bash
python3 demo.py
```

## Next

Backface culling, textures, a camera you can move, a rotating animation (GIF), and loading `.obj` models.
