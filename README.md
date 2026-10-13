# Neon Frontier

A cyberpunk, Space Invaders-style arcade game built with Pygame.

## Run

Use Python 3.8 or newer, install the dependency, then launch the game:

```bash
python -m pip install -r requirements.txt
python game.py
```

The game uses a 1920x1080 logical resolution and scales to fit the available
window while preserving its aspect ratio. Resize the window to change the
display size.

## Controls

- Press any key on the welcome screen to deploy.
- Use the left and right arrow keys to move.
- Hold Space to fire.
- On the game-over screen, press Enter, Space, or R to play again; press
  Escape or Q to exit.

Enemy formations get faster and fire more often as levels progress. New enemy
types appear at levels 5, 10, and 15. Destroying an enemy earns 100 points;
some enemies drop health pickups that restore a lost life, up to the maximum
of three.
