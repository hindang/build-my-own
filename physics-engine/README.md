# physics-engine: a 2D physics engine in Python

A small physics engine built from scratch, with no dependencies. Balls fall under gravity, bounce off walls and each other, and settle into piles. I wrote it to understand how game physics works.

![pile](pile.png)
![bounce](bounce.png)

## How it works

- **Integration:** each small time step, gravity changes the speed and the speed changes the position.
- **Collision detection:** two circles touch when the distance between their centers is less than the sum of their radii.
- **Collision response:** overlapping balls are pushed apart, then an impulse along the contact line changes their speeds. Mass and restitution set how much each ball changes.
- **Tested against real physics:** free fall distance, momentum, energy conservation and rebound height all match the textbook values.

## Run

```bash
python3 demo.py
```

## Next

Rotation and friction, rectangles (SAT collision), springs and constraints, a faster broad phase (grid), and a live animation.
