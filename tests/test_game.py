"""Headless tests: drive the game with scripted input and check the mechanics.

Run:  python3 tests/test_game.py          (add --shots to also save screenshots)
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["FOP_SAVE"] = os.path.join(__import__("tempfile").mkdtemp(), "save.json")   # never touch the real save
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import pygame  # noqa: E402
import filip_of_persia as fp  # noqa: E402

pygame.init()
screen = pygame.display.set_mode((fp.W, fp.H))
SHOTS = "--shots" in sys.argv
SHOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "screenshots")


class Driver:
    def __init__(self, level):
        self.g = fp.Game()
        self.g.new_game()
        if level:
            self.g.load(level)
        self.held = set()

    @property
    def p(self):
        return self.g.player

    def tick(self, n=1, pressed=(), special=()):
        for i in range(n):
            inp = fp.Inp()
            inp.held = set(self.held)
            if i == 0:
                inp.pressed = set(pressed)
                inp.special = set(special)
            self.g.update(inp)
            self.g.draw(screen)

    def hold(self, keys, n):
        self.held = set(keys)
        self.tick(n, pressed=keys)
        self.held = set()

    def until(self, keys, cond, limit=600):
        self.held = set(keys)
        first = True
        for _ in range(limit):
            self.tick(1, pressed=keys if first else ())
            first = False
            if cond():
                break
        self.held = set()
        return cond()

    def settle(self):
        self.tick(30)

    def shot(self, name):
        if SHOTS:
            os.makedirs(SHOT_DIR, exist_ok=True)
            img = pygame.transform.scale(screen, (fp.W * 2, fp.H * 2))
            pygame.image.save(img, os.path.join(SHOT_DIR, name))


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        check.failed = True


check.failed = False


def test_level1():
    d = Driver(0)
    p = d.p
    d.settle()
    d.shot("01_start.png")
    # walk right, fall into row 1
    d.until({'R'}, lambda: p.state == 'air')
    d.tick(40)
    check(p.row() == 1 and p.alive and p.hp == 3, f"drop to row 1 safely (row={p.row()}, hp={p.hp})")
    # running jump across the 2-tile gap (cols 12-13)
    d.held = {'R'}
    for _ in range(300):
        d.tick(1)
        if p.state == 'run' and p.col() == 11:
            d.held = {'R', 'U'}
        if p.state == 'air' and p.air_kind == 'rjump':
            d.tick(8)
            d.shot("02_running_jump.png")
            d.held = {'R', 'U'}
        if p.state == 'land':
            break
    d.held = set()
    d.settle()
    check(p.row() == 1 and p.col() == 14 and p.alive, f"running jump lands on col 14 (col={p.col()} row={p.row()} st={p.state})")
    # walk over loose floor quickly, stop on col 16
    d.until({'R'}, lambda: p.col() == 16 and p.x > 16 * 64 + 6)
    d.settle()
    check(p.col() == 16 and p.alive, f"crossed loose floor (col={p.col()}, alive={p.alive})")
    d.tick(40)
    check(p.lvl.tile(15, 1) == ' ', "loose floor collapsed")
    # careful steps across spikes
    for _ in range(12):
        d.hold({'R', 'SH'}, 19)
        if p.col() >= 18:
            break
    d.settle()
    check(p.alive and p.col() >= 18, f"careful steps over spikes (col={p.col()}, alive={p.alive})")
    d.shot("03_spikes.png")
    check(any(v > 0.5 for v in p.lvl.gates.values()) or p.lvl.plate_down.get((18, 1)), "plate opened gate")
    # run into room C -> fight
    d.until({'R'}, lambda: p.state == 'fight', 300)
    check(p.state == 'fight', "en garde when guard near")
    g = d.g.guards[0]
    for i in range(1500):
        if not g.alive:
            break
        if g.state == 'strike' and g.t == g.HIT - 5:
            d.tick(1, pressed={'U'})
        elif g.state in ('recoil', 'hurt') or (p.state == 'fight' and i % 25 == 0):
            d.tick(1, pressed={'SH'})
        else:
            d.tick(1)
        if i == 120:
            d.shot("04_swordfight.png")
    check(not g.alive and p.alive, f"guard defeated (guard hp={g.hp}, player hp={p.hp})")
    # go to far right, turn left, jump up, climb
    d.until({'R'}, lambda: p.col() == 29 and p.state == 'stand', 400)
    d.settle()
    d.hold({'L'}, 9)
    d.settle()
    d.held = {'U'}
    for i in range(80):
        d.tick(1)
        if p.state == 'hang' and i < 40:
            d.held = set()
            d.shot("05_hanging.png")
            d.held = {'U'}
    d.held = set()
    d.settle()
    check(p.row() == 0 and p.state == 'stand', f"climbed to row 0 (row={p.row()}, st={p.state})")
    d.until({'L'}, lambda: abs(p.x - (25 * 64 + 32)) < 10, 300)
    d.settle()
    d.tick(1)
    d.held = {'U'}
    d.tick(5)
    d.held = set()
    d.tick(120)
    check(d.g.level_idx == 1, f"exit reached -> level 2 (level={d.g.level_idx + 1})")
    d.tick(60)
    d.shot("06_level2.png")


def test_falls():
    d = Driver(0)
    p = d.p
    d.settle()
    # standing jump from row0 edge? Test fall damage: put player on row 0 above a 2-row drop.
    lvl = d.g.level
    for c in (8, 9):
        lvl.t[1][c] = ' '
        lvl.t[2][c] = '.'
    d.until({'R'}, lambda: p.state == 'air')
    d.tick(80)
    check(p.alive and p.hp == 2, f"two-row fall costs 1 hp (hp={p.hp})")


def test_climb_down_and_standing_jump():
    d = Driver(0)
    p = d.p
    d.settle()
    # careful step to the edge at col 7/8 of row 0
    for _ in range(30):
        d.hold({'R', 'SH'}, 19)
    d.settle()
    check(p.col() == 7 and p.alive and p.state == 'stand', f"careful step stops at edge (x={p.x:.0f})")
    d.tick(1, pressed={'D'})
    d.tick(40)
    check(p.state == 'hang', f"climb down to hang (st={p.state})")
    d.tick(1, pressed={'D'})
    d.tick(40)
    check(p.row() == 1 and p.alive, "let go and land on row 1")


def test_level3_shots():
    d = Driver(2)
    d.settle()
    d.until({'R'}, lambda: d.p.col() == 7, 300)
    for _ in range(3):
        d.hold({'R', 'SH'}, 19)
    d.tick(10)
    d.shot("07_level3.png")


def test_jump_up_grabs_ledge_behind():
    d = Driver(8)                     # The Tower: hole in the ceiling at col 18, ledge to its left
    p = d.p
    d.settle()
    p.x, p.face = 18 * 64 + 40, 1     # under the hole, facing the wall
    d.settle()
    d.held = {'U'}
    d.tick(90)
    d.held = set()
    d.settle()
    check(p.row() == 7 and p.state == 'stand', f"Up facing away still climbs (row={p.row()}, st={p.state})")


def test_death_prompt_stays():
    d = Driver(4)
    p = d.p
    d.settle()
    d.held = {'R'}
    for _ in range(200):
        d.tick(1)
        if not p.alive:
            break
    d.held = set()
    check(not p.alive, f"ran into the spikes (death={p.death})")
    d.tick(100)
    check(d.g.hud_message() == "Press ENTER to try again", f"prompt shown ({d.g.hud_message()!r})")
    d.tick(1, special={'SPACE'})
    check("LEFT" in (d.g.hud_message() or ""), "Space shows the time left")
    d.tick(200)
    check(d.g.hud_message() == "Press ENTER to try again", f"prompt back after the time message ({d.g.hud_message()!r})")
    d.tick(1, special={'ENTER'})
    check(p is not d.p and d.p.alive, "ENTER restarts the level")


def test_save_and_continue():
    fp.clear_save()
    g = fp.Game()
    check(g.save is None, "no save on a fresh install")
    g.new_game()
    g.load(5)
    g.player.hp, g.player.maxhp = 4, 5
    g.time_left = 20 * 60 * fp.FPS
    g.player.exited = True
    inp = fp.Inp()
    for _ in range(60):
        g.update(inp)
    check(g.level_idx == 6, f"level 6 finished -> level 7 (level={g.level_idx + 1})")
    sv = fp.read_save()
    check(sv is not None and sv['level'] == 6 and (sv['hp'], sv['maxhp']) == (4, 5), f"progress saved ({sv})")
    g2 = fp.Game()                    # the next launch
    g2.draw(screen)
    i = fp.Inp()
    i.special = {'ENTER'}
    g2.update(i)
    check(g2.mode == 'play' and g2.level_idx == 6 and (g2.player.hp, g2.player.maxhp) == (4, 5),
          f"ENTER on the title continues from level 7 (level={g2.level_idx + 1})")
    check(abs(g2.time_left - sv['time_left']) <= 1, "the hourglass is restored")
    g3 = fp.Game()
    i = fp.Inp()
    i.special = {'NEW'}
    g3.update(i)
    check(g3.level_idx == 0 and g3.time_left >= fp.TOTAL_TIME - 1, "N starts a new game")
    g2.load(len(fp.LEVELS) - 1)
    g2.player.exited = True
    for _ in range(60):
        g2.update(fp.Inp())
    check(g2.mode == 'win' and fp.read_save() is None, "winning clears the save")
    with open(fp.save_path(), "w") as fh:
        fh.write("{broken")
    check(fp.Game().save is None, "a damaged save file is ignored")
    fp.clear_save()


def title_shot():
    g = fp.Game()
    g.draw(screen)
    if SHOTS:
        os.makedirs(SHOT_DIR, exist_ok=True)
        pygame.image.save(pygame.transform.scale(screen, (fp.W * 2, fp.H * 2)), os.path.join(SHOT_DIR, "00_title.png"))


if __name__ == "__main__":
    title_shot()
    test_level1()
    test_falls()
    test_climb_down_and_standing_jump()
    test_level3_shots()
    test_jump_up_grabs_ledge_behind()
    test_death_prompt_stays()
    test_save_and_continue()
    print("FAILED" if check.failed else "ALL PASSED")
    sys.exit(1 if check.failed else 0)
