"""Scripted playthroughs of levels 4-10: proves every level can be finished.

Run:  python3 tests/test_levels.py          (add --shots to also save screenshots,
                                              -v to print every move)
"""
import os
import random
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
VERBOSE = "-v" in sys.argv
SHOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "screenshots")
L, R = -1, 1


class Dead(Exception):
    pass


class Bot:
    """Plays the game through the same input the keyboard gives."""

    def __init__(self, level):
        self.g = fp.Game()
        self.g.new_game()
        self.g.saved_hp = (3, 3)
        self.g.load(level)
        self.level = level
        self.tick(45)

    @property
    def p(self):
        return self.g.player

    @property
    def lvl(self):
        return self.g.level

    def log(self, what):
        if VERBOSE:
            p = self.p
            print(f"    {what:<22} col={p.col():2} row={p.row()} x={p.x:7.1f} st={p.state:<9} hp={p.hp}/{p.maxhp}")

    def tick(self, n=1, held=(), pressed=()):
        for i in range(n):
            inp = fp.Inp()
            inp.held = set(held)
            inp.pressed = set(pressed) if i == 0 else set()
            self.g.update(inp)
            if self.g.level_idx != self.level:
                return
            if not self.p.alive:
                self.g.draw(screen)
                raise Dead(f"died ({self.p.death}) at col {self.p.col()} row {self.p.row()}")
        self.g.draw(screen)

    def key(self, d):
        return 'R' if d > 0 else 'L'

    def until(self, held, cond, limit=900):
        first = True
        for _ in range(limit):
            if cond():
                return True
            self.tick(1, held, held if first else ())
            first = False
            if self.g.level_idx != self.level:
                return True
        return cond()

    def calm(self, limit=200):
        """Release everything until Filip stands (or fights)."""
        self.until((), lambda: self.p.state in ('stand', 'fight', 'hang'), limit)

    # ---- moves
    def face(self, d):
        if self.p.face != d:
            self.tick(9, {self.key(d)}, {self.key(d)})
            self.calm()

    def run_to(self, x):
        d = R if x > self.p.x else L
        if d * (x - self.p.x) >= 14:
            self.face(d)
            self.tick(1, {self.key(d)}, {self.key(d)})
            self.until({self.key(d)}, lambda: d * (x - self.p.x) < 14 or self.p.state in ('air', 'fight')
                       or (self.p.state == 'stand' and self.p.t > 2))
        self.calm()
        self.log(f"run_to {x:.0f}")

    def run_col(self, c):
        self.run_to(c * fp.TW + 32)

    def walk_off(self, d):
        """Run until falling, then land."""
        r0 = self.p.row()
        self.until({self.key(d)}, lambda: self.p.state == 'air')
        self.until((), lambda: self.p.state not in ('air',), 300)
        self.calm()
        self.log("walk_off")
        assert self.p.row() > r0, "did not drop"

    def wait_fall(self):
        self.until((), lambda: self.p.state == 'air', 120)
        self.until((), lambda: self.p.state != 'air', 300)
        self.calm()
        self.log("fell")

    def step(self, d, n=1):
        for _ in range(n):
            self.tick(19, {self.key(d), 'SH'}, {self.key(d)})
        self.calm()
        self.log(f"step x{n}")

    def step_to_col(self, d, c, limit=20):
        for _ in range(limit):
            if (d > 0 and self.p.col() >= c) or (d < 0 and self.p.col() <= c):
                break
            self.step(d)
        self.log(f"step_to {c}")

    def rjump(self, d, edge_c):
        """Running jump off the edge of column edge_c (the last floor tile)."""
        edge = (edge_c + 1) * fp.TW if d > 0 else edge_c * fp.TW
        self.until({self.key(d)}, lambda: d * (edge - self.p.x) < 70)
        self.until({self.key(d), 'U'}, lambda: self.p.state in ('land', 'hang', 'stand'), 300)
        if self.p.state == 'hang':
            self.log("rjump grabbed")
            self.climb_from_hang()
        self.calm()
        self.log("rjump")

    def sjump(self, d):
        self.until({self.key(d), 'U'}, lambda: self.p.state == 'air', 40)
        self.until((), lambda: self.p.state not in ('air', 'sjump'), 200)
        self.calm()
        self.log("sjump")

    def climb_from_hang(self):
        r = self.p.row()
        self.until({'U'}, lambda: self.p.state == 'stand' and self.p.row() < r, 120)
        self.tick(2)
        self.calm()

    def climb_up(self, d):
        self.face(d)
        r = self.p.row()
        ok = self.until({'U'}, lambda: self.p.state == 'stand' and self.p.row() < r, 160)
        self.tick(2)
        self.calm()
        self.log("climb_up")
        assert ok, "could not climb up"

    def drink(self):
        self.tick(1, (), {'SH'})
        self.tick(45)
        self.calm()
        self.log("drink")

    def fight(self, limit=4000):
        """Block every attack, counter after each parry, strike when the guard is open."""
        p = self.p
        for i in range(limit):
            foes = [g for g in self.g.guards if g.alive and g.row() == p.row() and abs(g.x - p.x) < 640]
            if not foes:
                break
            g = min(foes, key=lambda g: abs(g.x - p.x))
            if p.state in ('stand', 'run', 'stop', 'turn', 'rturn'):    # not engaged yet: go to the guard
                k = self.key(R if g.x > p.x else L)
                self.tick(1, {k}, {k} if p.state == 'stand' else ())
            elif g.state == 'strike' and g.t == g.HIT - 5:
                self.tick(1, (), {'U'})
            elif p.state == 'block' and p.parried:
                self.tick(1, (), {'SH'})
            elif g.state in ('recoil', 'hurt') and p.state == 'fight':
                self.tick(1, (), {'SH'})
            else:
                self.tick(1)
        self.tick(20)
        self.calm()
        self.log("fight won")

    def enter(self):
        ec, er = self.lvl.exit
        assert self.p.row() == er, "not on the exit row"
        self.run_to(ec * fp.TW + 32)
        self.until((), lambda: self.lvl.exit_open >= 0.95, 600)
        self.tick(1, {'U'}, {'U'})
        self.tick(5, {'U'})
        self.tick(130)
        self.log("enter")

    def shot(self, name):
        self.g.draw(screen)
        if SHOTS:
            os.makedirs(SHOT_DIR, exist_ok=True)
            img = pygame.transform.scale(screen, (fp.W * 2, fp.H * 2))
            pygame.image.save(img, os.path.join(SHOT_DIR, name))


# ------------------------------------------------------------ level scripts
def level4(b):        # The Old Aqueduct
    b.rjump(R, 9)                       # 3-tile gap over spikes: jump, grab, climb
    b.run_to(21 * 64)                   # run over the loose floor up to the closed gate
    b.tick(40)
    b.walk_off(L)                       # down through the hole the loose floor left
    b.run_col(19)
    b.fight()
    b.run_col(26)
    b.step_to_col(R, 28)                # careful steps over the spikes onto the plate
    b.face(L)
    b.step_to_col(L, 26)
    b.run_col(17)
    b.climb_up(R)
    b.shot("08_level4.png")
    b.enter()


def level5(b):        # The Hall of Pillars
    b.run_col(3)
    b.step_to_col(R, 6)
    b.rjump(R, 9)
    b.run_col(18)
    b.drink()
    b.run_col(16)
    b.walk_off(L)                       # loose floor gave way: down to row 1
    b.walk_off(L)                       # hole at col 13
    b.fight()
    b.run_col(17)                       # plate opens the gate
    b.walk_off(L)                       # hole at col 2 -> lower hall
    b.rjump(R, 9)
    b.run_col(17)                       # exit plate
    b.shot("09_level5.png")
    b.walk_off(R)
    b.run_col(12)
    b.step_to_col(L, 9)
    b.enter()


def level6(b):        # The Collapsing Bridge
    b.run_col(9)                        # over three loose floors
    b.climb_up(R)
    b.drink()                           # big potion
    b.walk_off(L)
    b.rjump(R, 12)
    b.run_col(19)
    b.fight()
    b.shot("10_level6.png")
    b.rjump(R, 32)                      # loose floors, then a 3-tile gap
    b.climb_up(R)
    b.enter()


def level7(b):        # The Treasury
    b.step_to_col(R, 6)
    b.run_col(7)
    b.drink()
    b.run_col(8)
    b.climb_up(R)
    b.run_col(11)                       # plate (the gate shuts again during the fight)
    b.fight()
    b.run_col(11)
    b.run_col(27)
    b.walk_off(R)                       # hole at col 28
    b.walk_off(L)                       # hole at col 27
    b.rjump(L, 20)
    b.fight()
    b.run_col(16)
    b.drink()
    b.run_col(8)
    b.drink()                           # big potion
    b.run_col(4)                        # exit plate
    b.shot("11_level7.png")
    b.walk_off(L)
    b.run_col(17)
    b.step_to_col(R, 20)
    b.enter()


def level8(b):        # The Barracks
    b.fight()
    b.run_col(7)
    b.step_to_col(R, 9)
    b.run_col(12)
    b.fight()
    b.walk_off(R)
    b.step_to_col(R, 23)
    b.run_col(28)                       # over the loose floors above the abyss
    b.drink()
    b.run_col(29)
    b.climb_up(R)
    b.run_col(32)
    b.fight()
    b.shot("12_level8.png")
    b.enter()


def level9(b):        # The Tower
    b.run_col(4)
    b.step_to_col(R, 7)
    b.run_col(12)
    b.drink()
    b.run_to(18 * 64 + 40)
    b.climb_up(L)                       # row 7
    b.fight()
    b.run_col(1)
    b.climb_up(R)                       # row 6, plate at col 16 opens the gate above
    b.run_to(18 * 64 + 40)
    b.climb_up(L)                       # row 5
    b.run_col(12)
    b.drink()
    b.run_col(1)
    b.climb_up(R)                       # row 4
    b.run_col(5)
    b.step_to_col(R, 9)
    b.fight()
    b.run_to(18 * 64 + 40)
    b.climb_up(L)                       # row 3
    b.fight()
    b.rjump(L, 9)
    b.run_col(1)
    b.climb_up(R)                       # row 2
    b.run_col(8)
    b.drink()
    b.run_to(18 * 64 + 40)
    b.climb_up(L)                       # row 1
    b.fight()
    b.run_col(10)                       # exit plate
    b.shot("13_level9.png")
    b.enter()


def level10(b):       # The Vizier's Throne
    b.rjump(R, 9)
    b.fight()
    b.run_col(19)
    b.step_to_col(R, 21)
    b.run_col(25)
    b.drink()
    b.walk_off(R)                       # hole at col 28
    b.walk_off(L)                       # hole at col 27
    b.walk_off(L)                       # down into the throne hall
    b.run_col(24)
    b.drink()
    b.run_col(23)
    b.step_to_col(L, 21)
    b.run_col(18)
    b.fight(8000)
    b.shot("14_level10.png")
    b.run_col(8)                        # exit plate
    b.enter()


SCRIPTS = [(3, level4), (4, level5), (5, level6), (6, level7), (7, level8), (8, level9), (9, level10)]


def play(idx, script, seed):
    random.seed(seed)
    b = Bot(idx)
    try:
        script(b)
    except Dead as e:
        return False, str(e)
    except AssertionError as e:
        return False, f"{e} (col {b.p.col()} row {b.p.row()} st={b.p.state})"
    done = b.g.level_idx != idx or b.g.mode == 'win'
    return done, f"hp {b.p.hp}/{b.p.maxhp}, {b.g.frame / fp.FPS:.0f} s"


if __name__ == "__main__":
    only = [int(a) for a in sys.argv[1:] if a.isdigit()]
    failed = False
    for idx, script in SCRIPTS:
        if only and idx + 1 not in only:
            continue
        for seed in (1, 2, 3):
            ok, info = play(idx, script, seed)
            title = fp.LEVELS[idx]["title"]
            print(f"{'PASS' if ok else 'FAIL'} level {idx + 1} {title} (seed {seed}): {info}")
            failed |= not ok
            if VERBOSE or not ok:
                break
    print("FAILED" if failed else "ALL PASSED")
    sys.exit(1 if failed else 0)
