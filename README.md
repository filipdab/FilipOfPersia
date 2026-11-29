# Filip of Persia

A cinematic dungeon platformer for **Windows, macOS and Linux**. It is a desktop game, not a browser game.
Filip has to escape the dungeons of the vizier Zahhak before the hourglass runs out.
He runs, jumps across chasms, hangs from ledges, dodges spikes, crumbling floors and gates, and duels palace guards.

![Title](screenshots/00_title.png)

📝 Blog post (PL): [Filip of Persia: jak powstała platformówka w lochach w jednym pliku Pythona](blog/2026-11-29-filip-of-persia.md)

| | |
|---|---|
| ![Start](screenshots/01_start.png) | ![Spikes and pressure plate](screenshots/03_spikes.png) |
| ![Sword fight](screenshots/04_swordfight.png) | ![Hanging from a ledge](screenshots/05_hanging.png) |
| ![Level 2](screenshots/06_level2.png) | ![Level 3](screenshots/07_level3.png) |
| ![Level 4: The Old Aqueduct](screenshots/08_level4.png) | ![Level 5: The Hall of Pillars](screenshots/09_level5.png) |
| ![Level 6: The Collapsing Bridge](screenshots/10_level6.png) | ![Level 7: The Treasury](screenshots/11_level7.png) |
| ![Level 8: The Barracks](screenshots/12_level8.png) | ![Level 9: The Tower](screenshots/13_level9.png) |
| ![Level 10: The Vizier's Throne](screenshots/14_level10.png) | |

## Levels

1. The Cells
2. The Cisterns
3. The Vizier's Gate
4. The Old Aqueduct: a chasm over spikes, a crumbling floor and a gate you open from below
5. The Hall of Pillars: two floors down, a timed gate and an exit plate
6. The Collapsing Bridge: crumbling floors over the abyss and a leap you only make by grabbing the far ledge
7. The Treasury: climb, fight, jump and come back to the exit plate
8. The Barracks: three guards and a tunnel above the abyss
9. The Tower: eight floors up, with a gate opened from the floor below
10. The Vizier's Throne: the vizier's champion guards the way out

Guards get faster and parry more often from level to level.

## Controls (classic keyboard scheme)

| Key | Action |
|---|---|
| Left / Right | run, turn |
| Shift + Left / Right | careful step (safe over spikes, stops at the edge) |
| Up | jump up, grab the ledge above, climb up, enter an open exit |
| Up + Left / Right | standing jump |
| Up while running | running jump (clears a two-tile chasm) |
| Down | crouch, climb down from an edge, let go of a ledge |
| Shift (in the air) | grab a ledge |
| Shift | drink a potion, strike with the sword in a fight |
| Up (in a fight) | parry, then Shift to counter-attack |
| Space | time left |
| Esc | pause |
| Ctrl+A / Ctrl+R | restart level / back to title |
| F11 or Alt+Enter | fullscreen |

Red potions restore one triangle of health. Golden potions raise your maximum health.
A fall of one floor is safe, a fall of two floors hurts, and a fall of three floors is deadly.
Stepping on a pressure plate raises the gates for a short time.

Progress is saved at the start of every level, together with your health and the time left.
On the title screen press **Enter** to continue from the last level reached, or **N** for a new game.
The save lives in `~/Library/Application Support/Filip of Persia` (macOS), `%APPDATA%\Filip of Persia` (Windows)
or `~/.local/share/filip-of-persia` (Linux), and is cleared when you escape.

## Running

Download a ready build for your system from **Actions → Build → Artifacts** (or from Releases), or run it from source:

```bash
pip install -r requirements.txt
python3 filip_of_persia.py
```

Builds are made with PyInstaller by `.github/workflows/build.yml`. Pushing a tag like `v1.0` attaches them to a GitHub Release.

## Tests

```bash
python3 tests/test_game.py           # headless mechanics test (plays through level 1)
python3 tests/test_game.py --shots   # also regenerates the screenshots
python3 tests/test_levels.py         # scripted playthroughs of levels 4-10 (--shots, -v)
```

All graphics and sounds are generated in code, so the game ships as a single Python file.
