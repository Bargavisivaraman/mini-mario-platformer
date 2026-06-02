# Mini Mario Platformer

Mini Mario Platformer is a beginner-friendly 2D platformer built with Python and Pygame. The player can run, jump, collect coins, avoid enemies, and reach the flag to win. This project demonstrates core game development concepts such as sprite movement, gravity, collision detection, scoring, and game state management.

**[Play it in your browser](https://bargavisivaraman.github.io/mini-mario-platformer/)** (no install needed, runs via WebAssembly)

![Gameplay screenshot](screenshots/gameplay.png)

## Gameplay

| Action | Keys |
| --- | --- |
| Move left | Left Arrow or `A` |
| Move right | Right Arrow or `D` |
| Jump | Space, Up Arrow or `W` (no double jump) |
| Restart after win / game over | `R` |
| Quit | `Q` or `Esc` |

Collect gold coins for points (10 each), avoid the purple patrolling enemies, and touch the green finish flag on the right to win. Falling off the bottom of the screen or touching an enemy ends the run.

## Features

- **Player movement** with horizontal control, gravity-based jumping, and double-jump prevention
- **Level design** with ground, floating platforms, scattered coins, and a finish flag
- **Enemies** that patrol back and forth between set boundaries
- **Score system** displayed live in the HUD
- **Game states**: start screen with instructions, game over screen, and win screen
- **No image assets required** — all sprites are drawn with Pygame primitives, so it runs anywhere

## Play online

The game is deployed to GitHub Pages and runs entirely in the browser:
**https://bargavisivaraman.github.io/mini-mario-platformer/**

It is compiled to WebAssembly with [pygbag](https://github.com/pygame-web/pygbag),
and every push to `main` automatically rebuilds and redeploys it via GitHub Actions
(see `.github/workflows/deploy.yml`).

## Requirements

- Python 3.8+
- Pygame (or Pygame CE)

## Setup and run

```bash
# 1. Create and activate a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install the dependency
pip install -r requirements.txt

# 3. Run the game
python main.py
```

> **Note:** On Python 3.13+ the classic `pygame` wheel may not be available yet.
> If `pip install pygame` fails to build, use the community edition instead:
> `pip install pygame-ce`. It is a drop-in replacement and imports as `pygame`.

## Project structure

```
mini-mario-platformer/
├── main.py            # Game loop, sprites, levels, and state management
├── requirements.txt   # Python dependencies
└── README.md          # This file
```

## How it works

The game runs a fixed-timestep loop at 60 FPS. Each frame it reads keyboard
input, updates the player (applying gravity and resolving platform collisions
one axis at a time), moves the enemies, checks for coin pickups and
win/lose conditions, then redraws the scene. A small state machine switches
between the start, playing, game over, and win screens.

## Possible extensions

- Add more levels and a level-select flow
- Scrolling camera for longer stages
- Sound effects and background music
- Animated sprite sheets in place of solid shapes
- A high-score file that persists between runs
