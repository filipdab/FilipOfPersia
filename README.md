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
```

All graphics and sounds are generated in code, so the game ships as a single Python file.
