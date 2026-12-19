# pyrayder
A simple raycasting engine created in Python 3 and Pygame. This is a labour of love written in my spare time and is very much a work
in progress.

![screenshot](https://i.stack.imgur.com/OLiVk.png)

## Setup
To run the project please make sure you have Python 3 installed. Make sure to enable the _configure PATH_ option if installing on Windows. Open the directory you have downloaded or git cloned the project into in a terminal and run:
```
pip install -r requirements.txt
```

You will can then run the project with:
```
python pyrayder
```

_NB: On some systems, you may need to type `python3` instead of `python`._

Use the arrow keys to move and turn, A and D to strafe, and Escape to quit.

Run the tests with `python -m unittest`.

## How a frame works

`Player.ray_direction()` sends one ray through each screen column.
`World.cast()` in `world.py` walks the map grid until it finds a wall or leaves the map.
`Renderer._draw_walls()` uses the hit depth to scale a vertical texture strip.
The wall IDs in `settings.py` start at 1 and follow the order of `WALL_TEXTURES`.

## Disclaimers
_This project uses simple image assets from Doom and Wolfenstein 3D for illustrative and educational purposes **only** under fair use.
These assets remain property of their respective owners and I claim no ownership over them._
