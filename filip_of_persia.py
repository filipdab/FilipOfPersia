#!/usr/bin/env python3
"""Filip of Persia - a cinematic dungeon platformer.

Run:  python3 filip_of_persia.py
Needs: pygame 2.x  (pip install pygame)
"""
import json
import math
import os
import random
import sys
from array import array

import pygame

# ---------------------------------------------------------------- constants
W, H = 640, 400
TW, TH = 64, 126            # tile size
RC, RR = 10, 3              # room size in tiles
VIEW_H = TH * RR            # 378
FPS = 60
GRAV = 0.42
MAXVY = 11.0
GATE_HOLD = 12 * FPS
TOTAL_TIME = 30 * 60 * FPS  # 30 minutes


def FS(r):
    """y of the floor surface of tile row r."""
    return r * TH + 118


def row_of(y):
    return int((y - 1) // TH)


def col_of(x):
    return int(x // TW)


# --------------------------------------------------------------- save game
def save_path():
    """Where progress is kept: the usual per-user data folder of each system."""
    if os.environ.get("FOP_SAVE"):
        return os.environ["FOP_SAVE"]
    home = os.path.expanduser("~")
    if sys.platform == "darwin":
        base = os.path.join(home, "Library", "Application Support", "Filip of Persia")
    elif sys.platform.startswith("win"):
        base = os.path.join(os.environ.get("APPDATA") or home, "Filip of Persia")
    else:
        base = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share"),
                            "filip-of-persia")
    return os.path.join(base, "save.json")


def read_save():
    """The saved checkpoint (start of the furthest level reached), or None."""
    try:
        with open(save_path(), encoding="utf-8") as fh:
            d = json.load(fh)
        lvl, hp, maxhp, t = int(d["level"]), int(d["hp"]), int(d["maxhp"]), int(d["time_left"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not (0 < lvl < len(LEVELS) and 1 <= hp <= maxhp <= 20 and t > 0):
        return None
    return dict(level=lvl, hp=hp, maxhp=maxhp, time_left=min(t, TOTAL_TIME))


def write_save(level, hp, maxhp, time_left):
    path = save_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(dict(level=level, hp=hp, maxhp=maxhp, time_left=time_left), fh)
        os.replace(tmp, path)
    except OSError:
        pass        # no save on a read-only disk: the game still plays


def clear_save():
    try:
        os.remove(save_path())
    except OSError:
        pass


def floor_hit(lvl, c, y0, y1):
    """Row whose floor is crossed when falling from y0 to y1 in column c (or None).

    A fast fall can skip a whole floor band in one frame, so every row in between is checked."""
    for r in range(row_of(y0), row_of(y1) + 1):
        if y0 < FS(r) <= y1 and lvl.support(c, r):
            return r
    return None


def lerp(a, b, k):
    return a + (b - a) * k


def clamp(v, a, b):
    return a if v < a else b if v > b else v


# ------------------------------------------------------------------- levels
# legend:  ' ' air   '#' wall   '.' floor   '^' spikes   '~' loose floor
#          '|' pillar   't' torch   'S' start   'p' potion   'P' big potion
#          'G' guard   'E' exit door   '0' exit plate
#          '1'-'4' pressure plate opening gates 'a'-'d'
#          'V' the vizier's champion (strongest guard)
LEVELS = [
    {"title": "The Cells", "skill": 0, "rooms": [[
        ["#S..t...  ",
         "#.p|....t.",
         "##########"],
        ["##########",
         "..  .~.^1.",
         "#.......p#"],
        ["###..E..t ",
         ".a..G.....",
         "##########"],
    ]]},
    {"title": "The Cisterns", "skill": 1, "rooms": [
        [["#S..t..|..",
          "#.p.......",
          "#. ..|a..."],
         ["  ..t.~.##",
          "  .^...1.#",
          "....^.P..#"]],
        [["#.t.....G.",
          "##########",
          "##########"],
         [". ..t...E#",
          "#....0...#",
          "##########"]],
    ]},
    {"title": "The Vizier's Gate", "skill": 2, "rooms": [[
        ["##########",
         "#S.t..p.^.",
         "##########"],
        ["####..P.t.",
         "..G...  ..",
         "######..##"],
        [" ...t.E..#",
         "..G.~.0..#",
         "##########"],
    ]]},
    # from here on a level is one full map: 10 columns and 3 rows per room
    {"title": "The Old Aqueduct", "skill": 1, "map": [
        "#S.t..|...   ....~..a...t.E..#",
        "##########   #.p.....t..G..^1.",
        "##########^^^#################",
    ]},
    {"title": "The Hall of Pillars", "skill": 2, "map": [
        "#S.t^^..|.  ..t~..p#",
        "##########^^# .....#",
        "#. .t.a.|..G.....1.#",
        "#..t..~~.. ..|...0 #",
        "#..Et....|^^..t..p.#",
        "####################",
    ]},
    {"title": "The Collapsing Bridge", "skill": 2, "map": [
        "######### P.######################## .E#",
        "#S.t..~~~..|.  .~...t..G.....~~~.   ...#",
        "######   ####  # ############^^^#   ####",
    ]},
    {"title": "The Treasury", "skill": 3, "map": [
        "##############################",
        "######## ..1t..G.|...a..t... #",
        "#S.t^^.p.################## .#",
        "# ..0.t.P.|.G...p.  .......t.#",
        "#..t....~.....|...^^...t..E..#",
        "########^#####################",
    ]},
    {"title": "The Barracks", "skill": 3, "map": [
        "########################################",
        "#S.t..G.^..t...|G.. ######### ..t.G..E.#",
        "###################..t^.~~..p.##########",
    ]},
    {"title": "The Tower", "skill": 4, "map": [
        "####################",
        "#..E..t...0..G..t. #",
        "# ...~~.P..t..~~...#",
        "#...t..  ...|..G.. #",
        "# ..t..^^..G..t....#",
        "#...|..t.a..p...t. #",
        "# ....t....|...t1..#",
        "#....t.~~..G.|...t #",
        "#S.t..^..|..p..t...#",
    ]},
    {"title": "The Vizier's Throne", "skill": 4, "map": [
        "##############################",
        "#S.t.|....   ..G.t..^..~.p.. #",
        "##########^^^##########^### .#",
        "#                         ...#",
        "#.Et..|.0...|.V..t..|.^.p....#",
        "##############################",
    ]},
]

GUARD_SKILL = [
    # hp, block chance, strike hit frame, cooldown range
    dict(hp=3, block=0.15, hit=18, cool=(90, 150)),
    dict(hp=4, block=0.35, hit=16, cool=(70, 120)),
    dict(hp=5, block=0.50, hit=14, cool=(50, 100)),
    dict(hp=5, block=0.58, hit=13, cool=(45, 90)),
    dict(hp=6, block=0.65, hit=13, cool=(40, 80)),
    dict(hp=8, block=0.72, hit=12, cool=(35, 70)),   # 'V': the vizier's champion
]
BOSS_SKILL = len(GUARD_SKILL) - 1


# -------------------------------------------------------------------- sound
class Sound:
    def __init__(self):
        self.s = {}
        self.ok = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            freq, size, ch = pygame.mixer.get_init()
            if abs(size) != 16:
                return
            self.sr, self.ch = freq, ch
            pygame.mixer.set_num_channels(16)
            self._build()
            self.ok = True
        except Exception:
            self.ok = False

    def synth(self, dur, fn, vol):
        sr = self.sr
        n = int(sr * dur)
        a = array('h')
        for i in range(n):
            v = fn(i / sr, i / n)
            v = -1.0 if v < -1 else 1.0 if v > 1 else v
            s = int(v * vol * 32767)
            a.append(s)
            if self.ch == 2:
                a.append(s)
        return pygame.mixer.Sound(buffer=a.tobytes())

    def _build(self):
        rnd = random.uniform
        sin, exp, tau = math.sin, math.exp, math.tau
        S = self.synth
        self.s['step'] = S(0.05, lambda t, p: rnd(-1, 1) * exp(-t * 70), 0.18)
        self.s['land'] = S(0.12, lambda t, p: (rnd(-1, 1) * 0.6 + sin(tau * 90 * t)) * exp(-t * 30), 0.35)
        self.s['thud'] = S(0.3, lambda t, p: (rnd(-1, 1) * 0.6 + sin(tau * 70 * t)) * exp(-t * 14), 0.6)
        self.s['clang'] = S(0.35, lambda t, p: (sin(tau * 1250 * t) + sin(tau * 1870 * t) * 0.7
                                                + sin(tau * 2630 * t) * 0.5) * exp(-t * 14) / 2, 0.45)
        self.s['hit'] = S(0.2, lambda t, p: (rnd(-1, 1) * 0.7 + sin(tau * 130 * t)) * exp(-t * 22), 0.5)
        self.s['swish'] = S(0.14, lambda t, p: rnd(-1, 1) * sin(math.pi * p) * 0.5, 0.25)
        self.s['gulp'] = S(0.45, lambda t, p: sin(tau * (260 + 300 * p) * t) * (0.6 + 0.4 * sin(tau * 18 * t))
                           * (1 - p), 0.3)
        self.s['gate'] = S(0.4, lambda t, p: (1 if sin(tau * 28 * t) > 0.9 else 0) * rnd(-1, 1), 0.35)
        self.s['click'] = S(0.06, lambda t, p: sin(tau * 700 * t) * exp(-t * 80), 0.35)
        self.s['crack'] = S(0.2, lambda t, p: rnd(-1, 1) * (1 if (int(t * 60) % 2) else 0.2) * (1 - p), 0.25)
        self.s['crumble'] = S(0.5, lambda t, p: rnd(-1, 1) * exp(-t * 6), 0.4)
        self.s['spike'] = S(0.18, lambda t, p: (rnd(-1, 1) * 0.5 + sin(tau * 2200 * t) * 0.5) * exp(-t * 20), 0.35)
        self.s['jump'] = S(0.1, lambda t, p: rnd(-1, 1) * (1 - p) * 0.4, 0.2)
        self.s['grab'] = S(0.07, lambda t, p: rnd(-1, 1) * exp(-t * 60), 0.25)

        def pluck(tt, f):
            return (sin(tau * f * tt) + 0.45 * sin(tau * 2 * f * tt) + 0.2 * sin(tau * 3 * f * tt)) * exp(-tt * 5)

        def melody(notes, step):
            def fn(t, p):
                v = 0.0
                for i, f in enumerate(notes):
                    st = i * step
                    if t >= st:
                        v += pluck(t - st, f) * 0.35
                return v
            return fn
        D, Eb, Fs, G, A, Bb, C, D5 = 293.66, 311.13, 369.99, 392.0, 440.0, 466.16, 523.25, 587.33
        self.s['jingle'] = S(2.2, melody([D, A, Bb, A, Fs, G, Eb, D], 0.17), 0.5)
        self.s['win'] = S(3.0, melody([D, Eb, Fs, G, A, Bb, C, D5, A, D5], 0.2), 0.5)
        self.s['die'] = S(2.2, melody([A, G, Fs, Eb, D, D / 2], 0.25), 0.5)

    def play(self, name):
        if self.ok and name in self.s:
            self.s[name].play()


# -------------------------------------------------------------------- level
class Level:
    def __init__(self, idx):
        spec = LEVELS[idx]
        self.idx, self.spec = idx, spec
        if "map" in spec:
            grid = list(spec["map"])
        else:
            grid = []
            for rrow in spec["rooms"]:
                for r in range(RR):
                    grid.append("".join(room[r] for room in rrow))
        self.rows, self.cols = len(grid), len(grid[0])
        assert all(len(g) == self.cols for g in grid), "ragged level"
        assert self.cols % RC == 0 and self.rows % RR == 0, "level must be whole rooms"
        self.t = [list(s) for s in grid]
        self.gates, self.gate_timer = {}, {}
        self.plates, self.plate_down = {}, {}
        self.potions, self.loose = {}, {}
        self.rubble = set()
        self.debris = []
        self.guard_spawns = []
        self.spike_up = {}
        self.exit = None
        self.start = (1, 0)
        exit_plate = False
        for r in range(self.rows):
            for c in range(self.cols):
                ch = self.t[r][c]
                if ch == 'S':
                    self.start, ch = (c, r), '.'
                elif ch == 'p':
                    self.potions[(c, r)], ch = 'small', '.'
                elif ch == 'P':
                    self.potions[(c, r)], ch = 'big', '.'
                elif ch == 'G':
                    self.guard_spawns.append((c, r, spec['skill']))
                    ch = '.'
                elif ch == 'V':
                    self.guard_spawns.append((c, r, BOSS_SKILL))
                    ch = '.'
                elif ch in 'abcd':
                    self.gates[(c, r)] = 0.0
                    self.gate_timer[(c, r)] = 0
                elif ch in '01234':
                    self.plates[(c, r)] = ch
                    self.plate_down[(c, r)] = False
                    exit_plate = exit_plate or ch == '0'
                elif ch == 'E':
                    self.exit = (c, r)
                elif ch == '^':
                    self.spike_up[(c, r)] = 0.0
                self.t[r][c] = ch
        self.exit_open = 0.0 if exit_plate else 1.0
        self.exit_target = self.exit_open
        self.close_tick = 0

    # --- queries
    def tile(self, c, r):
        if c < 0 or c >= self.cols or r < 0:
            return '#'
        if r >= self.rows:
            return ' '
        return self.t[r][c]

    def is_floor(self, c, r):
        return self.tile(c, r) not in ' #'

    def support(self, c, r):
        ch = self.tile(c, r)
        if ch == '#':
            return False
        return ch != ' ' or self.tile(c, r + 1) == '#'

    def blocks(self, c, r):
        return self.tile(c, r) == '#'

    def potion_near(self, x, r):
        for (c, rr) in self.potions:
            if rr == r and abs(c * TW + 40 - x) < 40:
                return (c, rr)
        return None

    def at_exit(self, p):
        if not self.exit or self.exit_open < 0.95:
            return False
        c, r = self.exit
        return p.row() == r and abs(p.x - (c * TW + 32)) < 26

    # --- dynamics
    def touch(self, c, r, game):
        if self.tile(c, r) == '~' and (c, r) not in self.loose:
            self.loose[(c, r)] = 0
            game.snd.play('crack')

    def update(self, game, occupied):
        for pos, ch in self.plates.items():
            down = pos in occupied
            if down and not self.plate_down[pos]:
                game.snd.play('click')
            self.plate_down[pos] = down
            if not down:
                continue
            if ch == '0':
                if self.exit_target < 1:
                    self.exit_target = 1.0
                    game.snd.play('gate')
            else:
                letter = chr(ord('a') + int(ch) - 1)
                for g in self.gates:
                    if self.t[g[1]][g[0]] == letter:
                        if self.gate_timer[g] == 0 and self.gates[g] < 0.99:
                            game.snd.play('gate')
                        self.gate_timer[g] = GATE_HOLD
        closing = False
        for g in self.gates:
            if self.gate_timer[g] > 0:
                self.gate_timer[g] -= 1
                self.gates[g] = min(1.0, self.gates[g] + 0.03)
            elif self.gates[g] > 0:
                self.gates[g] = max(0.0, self.gates[g] - 0.008)
                closing = True
        if closing:
            self.close_tick += 1
            if self.close_tick % 14 == 0:
                game.snd.play('click')
        if self.exit_open < self.exit_target:
            self.exit_open = min(self.exit_target, self.exit_open + 0.006)

        # spikes
        p = game.player
        for pos in self.spike_up:
            near = any(a.alive and a.row() == pos[1] and abs(a.col() - pos[0]) <= 1 and a.grounded()
                       for a in [p] + game.guards)
            v = self.spike_up[pos]
            if near:
                if v == 0:
                    game.snd.play('spike')
                self.spike_up[pos] = min(1.0, v + 0.2)
            else:
                self.spike_up[pos] = max(0.0, v - 0.03)

        # loose floors
        for pos in list(self.loose):
            self.loose[pos] += 1
            if self.loose[pos] >= 30:
                c, r = pos
                del self.loose[pos]
                self.t[r][c] = ' '
                self.debris.append(dict(x=c * TW + 32, y=float(FS(r)), vy=0.0, c=c, hit=False))
                game.snd.play('crumble')

        # falling debris
        for d in list(self.debris):
            d['vy'] = min(d['vy'] + GRAV, MAXVY)
            ny = d['y'] + d['vy']
            if (not d['hit'] and p.alive and p.state in GROUNDED_HURTABLE and abs(p.x - d['x']) < 30
                    and p.y - 95 < ny < p.y - 30):
                d['hit'] = True
                p.hurt(0, 'debris')
            hit = floor_hit(self, d['c'], d['y'], ny)
            if hit is not None:
                self.rubble.add((d['c'], hit))
                self.debris.remove(d)
                game.snd.play('thud')
                continue
            d['y'] = ny
            if ny > self.rows * TH + 100:
                self.debris.remove(d)


# ------------------------------------------------------------------- poses
L_TH, L_SH, L_TO, L_UA, L_FA, HEAD = 22, 22, 27, 14, 14, 7


def P(lean=0, hl=0, kl=0, hr=0, kr=0, al=0, el=0, ar=0, er=0):
    return dict(lean=lean, hl=hl, kl=kl, hr=hr, kr=kr, al=al, el=el, ar=ar, er=er)


STAND = P(2, 4, 4, -3, 2, -6, 14, 6, 14)
CROUCH = P(30, 100, 135, 85, 125, 45, 30, 55, 30)
LAND = P(22, 70, 100, 55, 85, 30, 30, 40, 30)
HANG = P(0, 4, 8, -6, 12, 160, 0, 160, 0)
PULL = P(10, 30, 40, 10, 30, 60, -140, 60, -140)
KNEEL = P(35, 50, 140, -20, 20, 20, 30, 40, 30)
GARDE = P(6, 28, 35, -22, 20, -25, 80, 65, -15)
BLOCK = P(-4, 22, 30, -20, 18, -25, 80, 140, -55)
LUNGE = P(18, 55, 40, -38, 8, -50, 30, 88, 0)
WIND = P(0, 20, 25, -18, 15, -20, 70, 125, 15)
HURT = P(-18, -6, 10, 12, 18, -40, 20, 30, 20)
DEAD = P(92, -88, 0, -92, 6, 70, 10, 110, 10)
RJUMP = P(20, 60, 70, -35, 45, -50, 30, 95, 20)
SJUMP = P(12, 45, 85, -15, 55, 110, 10, 70, 20)
FALL = P(-4, 22, 45, -10, 30, 150, 20, 120, 30)
UPJ = P(0, 4, 4, -4, 6, 172, 0, 172, 0)
DRINK = P(-12, 4, 4, -3, 2, -8, 14, 150, 125)
STOP = P(-12, 30, 10, -12, 30, -10, 20, 25, 20)
IDLE_G = P(0, 4, 4, -3, 2, -6, 14, 25, 25)

CLIMB_KEYS = [
    (0.00, (-10, 57), HANG),
    (0.40, (-6, 18), PULL),
    (0.70, (8, -14), KNEEL),
    (1.00, (16, -44), STAND),
]


def run_pose(ph, amp=1.0):
    s, c = math.sin(ph), math.cos(ph)
    return P(12 * amp, 40 * s * amp, (25 + 45 * max(0, c)) * amp, -40 * s * amp,
             (25 + 45 * max(0, -c)) * amp, -35 * s * amp, 40, 35 * s * amp, 40)


def step_pose(k):
    s = math.sin(math.pi * clamp(k, 0, 1))
    return P(4, 28 * s - 4, 30 * s + 4, 4 - 20 * s, 8 * s + 2, -6, 14, 6, 14)


def mix(a, b, k):
    return {key: lerp(a[key], b[key], k) for key in a}


GROUNDED = {'stand', 'run', 'stop', 'rturn', 'turn', 'step', 'crouch', 'rise', 'jumpup', 'sjump',
            'land', 'drink', 'enter', 'fight', 'fmove', 'strike', 'block', 'hurt'}
GROUNDED_HURTABLE = GROUNDED | {'hang', 'climb', 'climbdown'}
SWORD_STATES = {'fight', 'fmove', 'strike', 'block', 'hurt'}


# ------------------------------------------------------------------- actors
class Actor:
    HW = 11

    def __init__(self, game, x, y, face):
        self.game = game
        self.x, self.y, self.face = float(x), float(y), face
        self.state, self.t = 'stand', 0
        self.vx = self.vy = 0.0
        self.pose = dict(STAND)
        self.hoff = None
        self.phase = 0.0

    @property
    def lvl(self):
        return self.game.level

    @property
    def alive(self):
        return self.state != 'dead'

    def set(self, st):
        self.state, self.t = st, 0

    def row(self):
        return row_of(self.y)

    def col(self):
        return col_of(self.x)

    def grounded(self):
        return self.state in GROUNDED

    def room(self):
        return (col_of(self.x) // RC, row_of(self.y) // RR)

    def move_h(self, dx):
        if dx == 0:
            return False
        lvl = self.lvl
        nx = self.x + dx
        hit = False
        for r in {row_of(self.y), row_of(self.y - 80)}:
            if dx > 0:
                c = col_of(nx + self.HW)
                if lvl.blocks(c, r):
                    nx, hit = min(nx, c * TW - self.HW - 0.01), True
            else:
                c = col_of(nx - self.HW)
                if lvl.blocks(c, r):
                    nx, hit = max(nx, (c + 1) * TW + self.HW + 0.01), True
            for (gc, gr), op in lvl.gates.items():
                if gr != r or op >= 0.7:
                    continue
                bx = gc * TW + 40
                if dx > 0 and self.x + self.HW <= bx + 0.01 and nx + self.HW > bx:
                    nx, hit = bx - self.HW, True
                if dx < 0 and self.x - self.HW >= bx - 0.01 and nx - self.HW < bx:
                    nx, hit = bx + self.HW, True
        self.x = nx
        return hit


class Player(Actor):
    def __init__(self, game, x, y, face):
        super().__init__(game, x, y, face)
        self.hp = self.maxhp = 3
        self.air_kind, self.peak = 'fall', self.y
        self.ledge = None
        self.pending = None
        self.land_hard = False
        self.land_kind = None
        self.exited = False
        self.death = None
        self.ulock = False
        self.parried = False
        self.fdir = 0
        self.step_d = 0
        self.drink_pos = None

    # ---- helpers
    def foe(self, rng):
        best = None
        for g in self.game.guards:
            if g.alive and g.row() == self.row() and g.room() == self.room() and abs(g.x - self.x) < rng:
                if best is None or abs(g.x - self.x) < abs(best.x - self.x):
                    best = g
        return best

    def start_fall(self, vx):
        self.vx, self.vy = vx, 0.0
        self.air_kind, self.peak = 'fall', self.y
        self.pending = None
        self.set('air')

    def die(self, cause):
        if not self.alive:
            return
        self.hp = 0
        self.death = cause
        self.vx = self.vy = 0
        self.set('dead')
        self.game.snd.play('die')

    def hurt(self, dirn, cause='sword'):
        if not self.alive:
            return
        self.hp -= 1
        self.game.snd.play('hit')
        if self.hp <= 0:
            self.die(cause)
        else:
            self.set('hurt')

    def find_ledge(self, rl, lo, hi):
        """Ledge in row rl in the facing direction; returns boundary x."""
        lvl, f = self.lvl, self.face
        best = None
        c = col_of(self.x)
        for cf in (c - 1, c, c + 1, c + 2 * f):
            ca = cf - f
            xb = cf * TW if f > 0 else (cf + 1) * TW
            if not lvl.is_floor(cf, rl) or lvl.support(ca, rl):
                continue
            if lvl.tile(ca, rl) == '#' or lvl.tile(ca, rl + 1) == '#':
                continue
            rel = f * (xb - self.x)
            if lo <= rel <= hi and (best is None or abs(xb - self.x) < abs(best - self.x)):
                best = xb
        return best

    def hang_on(self, xb, rl):
        self.ledge = (xb, rl)
        self.x, self.y = xb - self.face * 10, FS(rl) + 100
        self.vx = self.vy = 0
        self.set('hang')
        self.game.snd.play('grab')

    def try_climb_down(self):
        lvl = self.lvl
        c, r = self.col(), self.row()
        if r + 1 >= lvl.rows or not lvl.is_floor(c, r):
            return False
        for s in (-self.face, self.face):
            ca = c + s
            xb = (c + 1) * TW if s > 0 else c * TW
            if (abs(xb - self.x) < 34 and not lvl.support(ca, r) and lvl.tile(ca, r) != '#'
                    and lvl.tile(ca, r + 1) != '#'):
                self.face = -s
                self.ledge = (xb, r)
                self.set('climbdown')
                return True
        return False

    def begin_rjump(self):
        r = self.row()
        for s in range(0, 84, 4):
            px = self.x + self.face * s
            if not self.lvl.support(col_of(px), r):
                self.pending = px - self.face * 16
                if self.face * (self.x - self.pending) >= 0:
                    self.do_rjump()
                return
        self.do_rjump()

    def do_rjump(self):
        self.pending = None
        self.vx, self.vy = self.face * 7.0, -5.5
        self.air_kind, self.peak = 'rjump', self.y
        self.set('air')
        self.game.snd.play('jump')

    # ---- main update
    def update(self, inp):
        self.t += 1
        if 'U' not in inp.held:
            self.ulock = False
        if self.state in GROUNDED:
            if abs(self.y - FS(self.row())) > 0.5 or not self.lvl.support(self.col(), self.row()):
                self.start_fall(self.vx * (0.6 if self.state in ('run', 'stop') else 0.3))
        getattr(self, 'st_' + self.state)(inp)
        if self.state in GROUNDED:
            self.lvl.touch(self.col(), self.row(), self.game)

    def st_stand(self, inp):
        self.vx = 0
        if self.foe(150):
            self.set('fight')
            return
        d = inp.dir()
        if 'U' in inp.held and not self.ulock:
            if d == -self.face:
                self.set('turn')
            elif d == self.face:
                self.set('sjump')
            elif self.lvl.at_exit(self):
                self.set('enter')
            else:
                self.set('jumpup')
            return
        if 'D' in inp.pressed and self.try_climb_down():
            return
        if 'D' in inp.held:
            self.set('crouch')
            return
        if 'SH' in inp.pressed and not d:
            pp = self.lvl.potion_near(self.x, self.row())
            if pp:
                self.drink_pos = pp
                self.set('drink')
                return
        if d:
            if d != self.face:
                self.set('turn')
            elif 'SH' in inp.held:
                self.set('step')
            else:
                self.set('run')

    def st_turn(self, inp):
        if self.t == 4:
            self.face = -self.face
        if self.t >= 8:
            self.set('stand')

    def st_run(self, inp):
        d = inp.dir()
        if self.pending is None:
            if 'U' in inp.held and not self.ulock:
                if self.t < 8:
                    self.set('sjump')
                    return
                self.begin_rjump()
                if self.state != 'run':
                    return
            elif d != self.face:
                self.set('rturn' if d == -self.face else 'stop')
                return
        if self.foe(150):
            self.pending = None
            self.vx = 0
            self.set('fight')
            return
        speed = min(3.4, 1.0 + self.t * 0.3)
        self.vx = self.face * speed
        if self.move_h(self.vx):
            self.vx, self.pending = 0, None
            self.set('stand')
            self.game.snd.play('land')
            return
        old = self.phase
        self.phase += speed * 0.1
        if int(old / math.pi) != int(self.phase / math.pi):
            self.game.snd.play('step')
        c, r = self.col(), self.row()
        if self.lvl.tile(c, r) == '^':
            self.die('spikes')
            return
        if self.pending is not None and self.face * (self.x - self.pending) >= 0:
            self.do_rjump()

    def st_stop(self, inp):
        self.vx *= 0.8
        self.move_h(self.vx)
        if self.lvl.tile(self.col(), self.row()) == '^' and abs(self.vx) > 1:
            self.die('spikes')
            return
        if self.t >= 10:
            self.vx = 0
            self.set('stand')

    def st_rturn(self, inp):
        if self.t < 6:
            self.vx *= 0.7
            self.move_h(self.vx)
        if self.t == 6:
            self.face = -self.face
            self.vx = 0
        if self.t >= 12:
            if inp.dir() == self.face:
                self.set('run')
                self.t = 6
            else:
                self.set('stand')

    def st_step(self, inp):
        if self.t == 1:
            r = self.row()
            dist = 17
            for s in range(1, 18):
                if not self.lvl.support(col_of(self.x + self.face * s), r):
                    dist = max(0, s - 3)
                    break
            self.step_d = dist / 16
        if self.t <= 16 and self.step_d:
            if self.move_h(self.face * self.step_d):
                self.step_d = 0
        if self.t == 12:
            self.game.snd.play('step')
        if self.t >= 18:
            self.set('stand')

    def st_crouch(self, inp):
        self.vx = 0
        if 'D' not in inp.held and self.t > 4:
            self.set('rise')

    def st_rise(self, inp):
        if self.t >= 8:
            self.set('stand')

    def st_jumpup(self, inp):
        if self.t <= 6 and inp.dir() == self.face:
            self.set('sjump')
            return
        if self.t == 10:
            r = self.row()
            xb = self.find_ledge(r - 1, -40, 66) if r > 0 else None
            if xb is None and r > 0:        # the ledge is behind Filip: turn and grab it anyway
                self.face = -self.face
                xb = self.find_ledge(r - 1, -40, 66)
                if xb is None:
                    self.face = -self.face
            if xb is not None:
                self.ledge = (xb, r - 1)
                self.sx, self.sy = self.x, self.y
                self.tx, self.ty = xb - self.face * 10, FS(r - 1) + 100
                self.set('grabup')
                self.game.snd.play('grab')
                return
            c = self.col()
            ceiling = r == 0 or self.lvl.tile(c, r - 1) == '#' or self.lvl.is_floor(c, r - 1)
            self.vx, self.vy = 0, (-3.2 if ceiling else -5.0)
            self.air_kind, self.peak = 'hop', self.y
            self.set('air')

    def st_grabup(self, inp):
        k = min(1.0, self.t / 8)
        self.x, self.y = lerp(self.sx, self.tx, k), lerp(self.sy, self.ty, k)
        if self.t >= 8:
            self.set('hang')

    def st_hang(self, inp):
        if 'U' in inp.held and not self.ulock:
            self.set('climb')
        elif 'D' in inp.pressed:
            xb, rl = self.ledge
            self.x = xb - self.face * 14
            self.start_fall(0)

    def st_climb(self, inp):
        if self.t >= 30:
            xb, rl = self.ledge
            self.x, self.y = xb + self.face * 16, FS(rl)
            self.ulock = True
            self.set('stand')

    def st_climbdown(self, inp):
        if self.t >= 28:
            xb, rl = self.ledge
            self.hang_on(xb, rl)

    def st_sjump(self, inp):
        if self.t >= 8:
            self.vx, self.vy = self.face * 4.2, -5.0
            self.air_kind, self.peak = 'jump', self.y
            self.set('air')
            self.game.snd.play('jump')

    def st_air(self, inp):
        lvl = self.lvl
        py = self.y
        self.vy = min(self.vy + GRAV, MAXVY)
        if self.vx and self.move_h(self.vx):
            self.vx = 0
        ny = py + self.vy
        self.peak = min(self.peak, ny)
        if self.vy > 0:
            rr = row_of(ny)
            if self.air_kind in ('jump', 'rjump') or 'SH' in inp.held:
                rl = rr - 1
                if rl >= 0 and py < FS(rl) + 100 <= ny:
                    xb = self.find_ledge(rl, -14, 30)
                    if xb is not None:
                        self.hang_on(xb, rl)
                        return
            hit = floor_hit(lvl, col_of(self.x), py, ny)
            if hit is not None:
                self.y = FS(hit)
                self.landed()
                return
        self.y = ny
        if self.y > lvl.rows * TH + 60:
            self.die('abyss')

    def landed(self):
        dist = self.y - self.peak
        kind = self.air_kind
        self.vy = 0
        self.vx = 0
        if dist > 300:
            self.game.snd.play('thud')
            self.die('fall')
            return
        if self.lvl.tile(self.col(), self.row()) == '^' and kind != 'hop':
            self.die('spikes')
            return
        self.land_kind = kind
        self.set('land')
        if dist > 189:
            self.land_hard = True
            self.game.snd.play('thud')
            self.hp -= 1
            if self.hp <= 0:
                self.die('fall')
        else:
            self.land_hard = False
            self.game.snd.play('land')

    def st_land(self, inp):
        n = 22 if self.land_hard else 6
        if self.t >= n:
            if self.land_kind == 'rjump' and not self.land_hard and inp.dir() == self.face:
                self.set('run')
                self.t = 10
            else:
                self.set('stand')

    def st_drink(self, inp):
        if self.t == 20 and self.drink_pos in self.lvl.potions:
            kind = self.lvl.potions.pop(self.drink_pos)
            if kind == 'big':
                self.maxhp += 1
                self.hp = self.maxhp
                self.game.show_msg("You feel stronger!", 120)
            else:
                self.hp = min(self.maxhp, self.hp + 1)
            self.game.snd.play('gulp')
        if self.t >= 40:
            self.set('stand')

    def st_enter(self, inp):
        ec, er = self.lvl.exit
        tx = ec * TW + 32
        if abs(self.x - tx) > 1:
            self.x += 1 if tx > self.x else -1
        if self.t >= 60:
            self.exited = True

    # ---- sword fighting
    def st_fight(self, inp):
        self.vx = 0
        g = self.foe(260)
        if not g:
            self.set('stand')
            return
        self.face = 1 if g.x > self.x else -1
        d = inp.dir()
        if 'SH' in inp.pressed:
            self.set('strike')
            self.game.snd.play('swish')
        elif 'U' in inp.pressed:
            self.parried = False
            self.set('block')
        elif d:
            self.fdir = 1 if d == self.face else -1
            self.set('fmove')

    def st_fmove(self, inp):
        g = self.foe(260)
        if self.t <= 10:
            step = 1.8 if self.fdir > 0 else -1.5
            if g and self.fdir > 0 and abs(g.x - self.x) - step < 40:
                step = 0
            self.move_h(self.face * step)
        if self.t >= 12:
            self.set('fight' if g else 'stand')

    def st_strike(self, inp):
        if self.t == 9:
            g = self.foe(260)
            if g and 25 < abs(g.x - self.x) < 105:     # same reach as the guards
                g.struck(self)
        if self.t >= 20:
            self.set('fight')

    def st_block(self, inp):
        if self.parried and 'SH' in inp.pressed:
            self.parried = False
            self.set('strike')
            self.game.snd.play('swish')
            return
        if self.t >= 16:
            self.set('fight')

    def st_hurt(self, inp):
        if self.t < 6:
            self.move_h(-self.face * 2)
        if self.t >= 16:
            self.set('fight' if self.foe(260) else 'stand')

    def st_dead(self, inp):
        lvl = self.lvl
        if abs(self.y - FS(self.row())) > 0.5 or not lvl.support(self.col(), self.row()):
            if self.y > lvl.rows * TH + 200:
                return
            self.vy = min(self.vy + GRAV, MAXVY)
            ny = self.y + self.vy
            hit = floor_hit(lvl, self.col(), self.y, ny)
            if hit is not None:
                self.y = FS(hit)
                self.vy = 0
            else:
                self.y = ny

    # ---- animation
    def target_pose(self):
        st, t = self.state, self.t
        if st == 'run':
            return run_pose(self.phase), None
        if st == 'stop':
            return STOP, None
        if st == 'rturn':
            return (STOP if t < 6 else run_pose(self.phase, 0.5)), None
        if st == 'step':
            return step_pose(t / 18), None
        if st == 'enter':
            return run_pose(t * 0.15, 0.5), None
        if st == 'crouch':
            return CROUCH, None
        if st == 'rise':
            return LAND, None
        if st == 'land':
            return (CROUCH if self.land_hard else LAND), None
        if st == 'jumpup':
            return (CROUCH if t < 6 else UPJ), None
        if st == 'sjump':
            return (CROUCH if t < 5 else SJUMP), None
        if st in ('grabup', 'hang'):
            return HANG, (self.x, self.y - 43)
        if st == 'climb':
            return climb_frame(self, t / 30)
        if st == 'climbdown':
            return climb_frame(self, 1 - t / 28)
        if st == 'air':
            k = self.air_kind
            if k == 'rjump':
                return (RJUMP if self.vy < 4 else FALL), None
            if k == 'jump':
                return (SJUMP if self.vy < 4 else FALL), None
            if k == 'hop':
                return UPJ, None
            return FALL, None
        if st == 'drink':
            return (DRINK if 6 < t < 34 else STAND), None
        if st in ('fight', 'fmove'):
            return GARDE, None
        if st == 'strike':
            return (WIND if t < 4 else LUNGE if t < 13 else GARDE), None
        if st == 'block':
            return BLOCK, None
        if st == 'hurt':
            return HURT, None
        if st == 'dead':
            return DEAD, None
        return STAND, None


def climb_frame(a, k):
    k = clamp(k, 0.0, 1.0)
    xb, rl = a.ledge
    L = FS(rl)
    for i in range(len(CLIMB_KEYS) - 1):
        k0, o0, p0 = CLIMB_KEYS[i]
        k1, o1, p1 = CLIMB_KEYS[i + 1]
        if k <= k1:
            u = (k - k0) / (k1 - k0)
            ox, oy = lerp(o0[0], o1[0], u), lerp(o0[1], o1[1], u)
            return mix(p0, p1, u), (xb + ox * a.face, L + oy)
    return STAND, (xb + 16 * a.face, L - 44)


class Guard(Actor):
    def __init__(self, game, x, y, face, skill):
        super().__init__(game, x, y, face)
        sk = GUARD_SKILL[skill]
        self.skill = skill
        self.hp = self.maxhp = sk['hp']
        self.block_p = sk['block']
        self.HIT = sk['hit']
        self.cool_rng = sk['cool']
        self.cool = random.randint(*self.cool_rng)
        self.vuln = 0
        self.state = 'idle'

    def grounded(self):
        return True

    def walk(self, dx):
        p = self.game.player
        nx = self.x + dx
        if not self.lvl.support(col_of(nx + (8 if dx > 0 else -8)), self.row()):
            return
        if p.alive and p.row() == self.row() and abs(p.x - nx) < 36 and abs(p.x - nx) < abs(p.x - self.x):
            return
        self.move_h(dx)

    def struck(self, p):
        if self.state == 'strike' and self.t < self.HIT:
            self.take_hit()
            return
        if self.state in ('guard', 'block', 'idle') and self.vuln <= 0 and random.random() < self.block_p:
            self.set('block')
            self.game.snd.play('clang')
            self.cool = min(self.cool, 25)
            return
        self.take_hit()

    def take_hit(self):
        self.hp -= 1
        self.game.snd.play('hit')
        if self.hp <= 0:
            self.set('dead')
        else:
            self.set('hurt')
            self.cool = max(self.cool, 30)

    def update(self):
        self.t += 1
        if self.vuln > 0:
            self.vuln -= 1
        if self.state == 'dead':
            return
        p = self.game.player
        eng = (p.alive and p.row() == self.row() and p.room() == self.room()
               and abs(p.x - self.x) < 320)
        if not eng:
            if self.state != 'strike' or self.t > self.HIT + 14:
                self.state = 'idle'
            return
        self.face = 1 if p.x > self.x else -1
        d = abs(p.x - self.x)
        st = self.state
        if st in ('idle', 'guard'):
            self.state = 'guard'
            if d > 78:
                self.walk(self.face * 1.5)
            elif d < 50:
                self.walk(-self.face * 1.0)
            self.cool -= 1
            if self.cool <= 0 and d < 100 and p.state in GROUNDED:
                self.set('strike')
                self.game.snd.play('swish')
        elif st == 'strike':
            if self.t == self.HIT:
                if abs(p.x - self.x) < 105 and p.alive and p.state in GROUNDED:
                    if p.state == 'block' and p.t <= 13:
                        self.game.snd.play('clang')
                        self.set('recoil')
                        self.vuln = 40
                        p.parried = True
                        return
                    p.hurt(self.face)
            if self.t >= self.HIT + 14:
                self.set('guard')
                self.cool = random.randint(*self.cool_rng)
        elif st == 'block':
            if self.t >= 14:
                self.set('guard')
        elif st in ('hurt', 'recoil'):
            if self.t < 6 and st == 'hurt':      # a parried guard staggers in place: open to a counter
                self.walk(-self.face * 2)
            if self.t >= 18:
                self.set('guard')

    def target_pose(self):
        st, t = self.state, self.t
        if st == 'idle':
            return IDLE_G, None
        if st == 'guard':
            return GARDE, None
        if st == 'strike':
            return (WIND if t < self.HIT - 6 else LUNGE if t < self.HIT + 6 else GARDE), None
        if st == 'block':
            return BLOCK, None
        if st in ('hurt', 'recoil'):
            return HURT, None
        if st == 'dead':
            return DEAD, None
        return IDLE_G, None


# ---------------------------------------------------------------- rendering
def shade(c, k):
    return tuple(clamp(int(v * k), 0, 255) for v in c)


FILIP_PAL = dict(pants=(236, 236, 240), torso=(62, 108, 190), sash=(200, 40, 40), skin=(232, 172, 122),
                 hair=(45, 28, 18), band=(200, 40, 40), hat=None)
GUARD_PALS = [
    dict(pants=(150, 64, 56), torso=(105, 40, 36), sash=(230, 200, 80), skin=(190, 130, 90),
         hair=(30, 20, 10), band=None, hat=(230, 200, 80)),
    dict(pants=(70, 120, 80), torso=(40, 82, 52), sash=(220, 220, 220), skin=(185, 125, 85),
         hair=(30, 20, 10), band=None, hat=(235, 235, 235)),
    dict(pants=(80, 58, 120), torso=(46, 30, 82), sash=(210, 60, 60), skin=(175, 118, 80),
         hair=(20, 14, 8), band=None, hat=(210, 60, 60)),
    dict(pants=(60, 60, 70), torso=(34, 34, 42), sash=(190, 190, 205), skin=(180, 122, 84),
         hair=(18, 12, 8), band=None, hat=(190, 190, 205)),
    dict(pants=(140, 30, 40), torso=(92, 16, 26), sash=(240, 170, 40), skin=(178, 120, 82),
         hair=(18, 12, 8), band=None, hat=(240, 170, 40)),
    dict(pants=(24, 22, 28), torso=(14, 12, 18), sash=(250, 205, 70), skin=(168, 112, 76),
         hair=(10, 8, 6), band=None, hat=(250, 205, 70)),
]


def compute_joints(p, f):
    def lb(x, y, ang, ln):
        a = math.radians(ang)
        return (x + math.sin(a) * ln * f, y + math.cos(a) * ln)
    kL = lb(0, 0, p['hl'], L_TH)
    fL = lb(kL[0], kL[1], p['hl'] - p['kl'], L_SH)
    kR = lb(0, 0, p['hr'], L_TH)
    fR = lb(kR[0], kR[1], p['hr'] - p['kr'], L_SH)
    le = math.radians(p['lean'])
    sh = (math.sin(le) * L_TO * f, -math.cos(le) * L_TO)
    hd = (sh[0] + math.sin(le) * (HEAD + 3) * f, sh[1] - math.cos(le) * (HEAD + 3))
    eL = lb(sh[0], sh[1], p['al'], L_UA)
    hL = lb(eL[0], eL[1], p['al'] + p['el'], L_FA)
    eR = lb(sh[0], sh[1], p['ar'], L_UA)
    hR = lb(eR[0], eR[1], p['ar'] + p['er'], L_FA)
    return dict(kL=kL, fL=fL, kR=kR, fR=fR, sh=sh, hd=hd, eL=eL, hL=hL, eR=eR, hR=hR)


def seg(surf, col, a, b, w):
    pygame.draw.line(surf, col, a, b, w)
    pygame.draw.circle(surf, col, (int(a[0]), int(a[1])), w // 2)
    pygame.draw.circle(surf, col, (int(b[0]), int(b[1])), w // 2)


def draw_actor(surf, a, ox, oy, pal, sword):
    tgt, hip = a.target_pose()
    for k, v in tgt.items():
        a.pose[k] += (v - a.pose[k]) * 0.4
    p, f = a.pose, a.face
    J = compute_joints(p, f)
    if hip is None:
        pts = [J[k][1] for k in ('fL', 'fR', 'kL', 'kR', 'hL', 'hR', 'sh', 'eL', 'eR')]
        pts.append(J['hd'][1] + HEAD)
        low = max(pts) + 1
        tx, ty = a.x, a.y - low
    else:
        tx, ty = hip
    off = (tx - a.x, ty - a.y)
    if a.hoff is None or abs(off[1] - a.hoff[1]) > 70 or abs(off[0] - a.hoff[0]) > 40:
        a.hoff = off
    else:
        a.hoff = (lerp(a.hoff[0], off[0], 0.5), lerp(a.hoff[1], off[1], 0.5))
    hx, hy = a.x + a.hoff[0] - ox, a.y + a.hoff[1] - oy

    def Q(q):
        return (int(hx + q[0]), int(hy + q[1]))
    dark = 0.62
    # far leg + arm
    seg(surf, shade(pal['pants'], dark), Q((0, 0)), Q(J['kL']), 7)
    seg(surf, shade(pal['pants'], dark), Q(J['kL']), Q(J['fL']), 6)
    pygame.draw.line(surf, shade(pal['pants'], dark * 0.8), Q(J['fL']), Q((J['fL'][0] + 6 * f, J['fL'][1])), 3)
    seg(surf, shade(pal['skin'], dark), Q(J['sh']), Q(J['eL']), 5)
    seg(surf, shade(pal['skin'], dark), Q(J['eL']), Q(J['hL']), 4)
    # torso
    sx, sy = J['sh']
    ln = math.hypot(sx, sy) or 1
    nx, ny = -sy / ln, sx / ln
    torso = [Q((nx * 5, ny * 5)), Q((sx + nx * 6, sy + ny * 6)), Q((sx - nx * 6, sy - ny * 6)), Q((-nx * 5, -ny * 5))]
    pygame.draw.polygon(surf, pal['torso'], torso)
    seg(surf, pal['sash'], Q((0, 0)), Q((sx * 0.18, sy * 0.18)), 9)
    # head
    hdx, hdy = J['hd']
    pygame.draw.circle(surf, pal['skin'], Q((hdx, hdy)), HEAD)
    if pal['hat']:
        pygame.draw.ellipse(surf, pal['hat'], (Q((hdx - 8, hdy - 11))[0], Q((hdx, hdy - 11))[1], 16, 10))
        pygame.draw.circle(surf, pal['hat'], Q((hdx - 2 * f, hdy - 10)), 4)
    else:
        pygame.draw.circle(surf, pal['hair'], Q((hdx - 2 * f, hdy - 2)), HEAD - 1)
        pygame.draw.circle(surf, pal['skin'], Q((hdx + 1.5 * f, hdy + 1)), HEAD - 2)
        if pal['band']:
            pygame.draw.line(surf, pal['band'], Q((hdx - 7 * f, hdy - 3)), Q((hdx + 5 * f, hdy - 4)), 2)
    pygame.draw.circle(surf, (20, 10, 10), Q((hdx + 4 * f, hdy - 1)), 1)
    # near leg
    seg(surf, pal['pants'], Q((0, 0)), Q(J['kR']), 7)
    seg(surf, pal['pants'], Q(J['kR']), Q(J['fR']), 6)
    pygame.draw.line(surf, shade(pal['pants'], 0.8), Q(J['fR']), Q((J['fR'][0] + 6 * f, J['fR'][1])), 3)
    # near arm + sword
    seg(surf, pal['skin'], Q(J['sh']), Q(J['eR']), 5)
    seg(surf, pal['skin'], Q(J['eR']), Q(J['hR']), 4)
    if sword:
        ang = math.radians(p['ar'] + p['er'])
        dx, dy = math.sin(ang) * f, math.cos(ang)
        hxp, hyp = J['hR']
        tip = (hxp + dx * 32, hyp + dy * 32)
        pygame.draw.line(surf, (225, 228, 238), Q((hxp, hyp)), Q(tip), 2)
        px_, py_ = -dy, dx
        pygame.draw.line(surf, (200, 170, 60), Q((hxp + px_ * 4 + dx * 3, hyp + py_ * 4 + dy * 3)),
                         Q((hxp - px_ * 4 + dx * 3, hyp - py_ * 4 + dy * 3)), 2)


def make_glow(radius, col):
    g = pygame.Surface((radius * 2, radius * 2))
    g.fill((0, 0, 0))
    for r in range(radius, 0, -2):
        k = (1 - r / radius) ** 2
        pygame.draw.circle(g, shade(col, k), (radius, radius), r)
    return g


def build_bg(lvl):
    rng = random.Random(4242 + lvl.idx)
    s = pygame.Surface((lvl.cols * TW, lvl.rows * TH))
    s.fill((20, 24, 42))
    for r in range(lvl.rows):
        for c in range(lvl.cols):
            x, y = c * TW, r * TH
            cell = pygame.Rect(x, y, TW, TH)
            s.set_clip(cell)
            if lvl.t[r][c] == '#':
                s.fill((48, 56, 82), cell)
                for i, by in enumerate(range(y, y + TH, 21)):
                    offs = 0 if (by // 21) % 2 == 0 else 20
                    for bx in range(x - 40 + offs, x + TW, 40):
                        v = rng.randint(-9, 9)
                        pygame.draw.rect(s, (86 + v, 98 + v, 130 + v), (bx + 1, by + 1, 38, 19))
                        pygame.draw.line(s, (116 + v, 128 + v, 160 + v), (bx + 1, by + 1), (bx + 38, by + 1))
                        pygame.draw.line(s, (60, 68, 94), (bx + 1, by + 19), (bx + 38, by + 19))
                if lvl.tile(c, r - 1) != '#':
                    pygame.draw.rect(s, (130, 140, 172), (x, y, TW, 5))
                if lvl.tile(c - 1, r) != '#':
                    pygame.draw.rect(s, (36, 42, 62), (x, y, 4, TH))
                if lvl.tile(c + 1, r) != '#':
                    pygame.draw.rect(s, (40, 46, 68), (x + TW - 4, y, 4, TH))
            else:
                s.fill((22, 26, 44), cell)
                for by in range(y - (y % 14), y + TH, 14):
                    offs = 0 if (by // 14) % 2 == 0 else 16
                    for bx in range(x - 32 + offs - (x % 32), x + TW, 32):
                        v = rng.randint(-6, 6)
                        pygame.draw.rect(s, (34 + v, 42 + v, 68 + v), (bx + 1, by + 1, 30, 12))
                        if rng.random() < 0.08:
                            pygame.draw.line(s, (24, 28, 46), (bx + 6, by + 3), (bx + 12, by + 9))
            s.set_clip(None)
    # decorations
    for r in range(lvl.rows):
        for c in range(lvl.cols):
            x, y = c * TW, r * TH
            ch = lvl.t[r][c]
            fy = FS(r)
            if ch == '|':
                pygame.draw.rect(s, (80, 90, 120), (x + 22, y + 10, 20, fy - y - 14))
                pygame.draw.rect(s, (112, 122, 154), (x + 22, y + 10, 5, fy - y - 14))
                pygame.draw.rect(s, (54, 62, 86), (x + 37, y + 10, 5, fy - y - 14))
                pygame.draw.rect(s, (100, 110, 142), (x + 16, y + 2, 32, 9))
                pygame.draw.rect(s, (100, 110, 142), (x + 17, fy - 12, 30, 7))
            elif ch == 't':
                pygame.draw.rect(s, (30, 26, 24), (x + 29, y + 52, 6, 16))
                pygame.draw.rect(s, (70, 56, 40), (x + 24, y + 47, 16, 6))
            elif ch == 'E':
                pygame.draw.rect(s, (118, 128, 160), (x + 2, fy - 98, 60, 96))
                pygame.draw.rect(s, (90, 100, 130), (x + 2, fy - 98, 60, 8))
                pygame.draw.rect(s, (6, 6, 12), (x + 10, fy - 88, 44, 86))
                for i in range(6):
                    yy = fy - 14 - i * 12
                    pygame.draw.rect(s, (26 - i * 3, 26 - i * 3, 40 - i * 4), (x + 10 + i * 3, yy, 44 - i * 6, 4))
    return s


class Assets:
    def __init__(self):
        self.glow = make_glow(70, (70, 38, 12))
        self.font = pygame.font.Font(None, 22)
        self.mid = pygame.font.Font(None, 34)
        self.big = pygame.font.Font(None, 80)
        self.small = pygame.font.Font(None, 19)


def draw_cells(surf, lvl, ox, oy, c0, r0, frame, A):
    for r in range(r0, r0 + RR):
        for c in range(c0, c0 + RC):
            ch = lvl.tile(c, r)
            x, y = c * TW - ox, r * TH - oy
            fy = FS(r) - oy
            if ch == 't':
                fl = random.random()
                cx, by = x + 32, y + 46
                surf.blit(A.glow, (cx - 70, by - 70), special_flags=pygame.BLEND_ADD)
                h1 = 14 + fl * 6
                pygame.draw.polygon(surf, (235, 110, 30), [(cx - 6, by), (cx + 6, by), (cx + random.uniform(-3, 3), by - h1)])
                pygame.draw.polygon(surf, (255, 220, 90), [(cx - 3, by), (cx + 3, by), (cx + random.uniform(-2, 2), by - h1 * 0.6)])
            if ch == 'E':
                op = lvl.exit_open
                hgt = int(86 * (1 - op))
                if hgt > 0:
                    pygame.draw.rect(surf, (72, 82, 110), (x + 10, fy - 88, 44, hgt))
                    for yy in range(fy - 88 + hgt - 1, fy - 88, -12):
                        pygame.draw.line(surf, (50, 58, 80), (x + 10, yy), (x + 53, yy))
            if ch in ' #':
                continue
            sh = 0
            if (c, r) in lvl.loose:
                sh = random.choice((-1, 0, 1, 2))
            top, front, edge = (112, 122, 154), (62, 70, 96), (38, 44, 64)
            if ch == '~':
                top = (104, 112, 142)
            pygame.draw.rect(surf, top, (x, fy - 6 + sh, TW, 8))
            pygame.draw.rect(surf, front, (x, fy + 2 + sh, TW, 6))
            pygame.draw.line(surf, edge, (x, fy + 2 + sh), (x + TW - 1, fy + 2 + sh))
            pygame.draw.line(surf, edge, (x + TW - 1, fy - 6 + sh), (x + TW - 1, fy + 7 + sh))
            if ch == '~':
                pygame.draw.line(surf, edge, (x + 18, fy - 6 + sh), (x + 26, fy + 1 + sh))
                pygame.draw.line(surf, edge, (x + 40, fy - 6 + sh), (x + 34, fy + 1 + sh))
            if not lvl.is_floor(c - 1, r):
                pygame.draw.line(surf, (140, 150, 180), (x, fy - 6), (x, fy + 7))
            if ch in '01234':
                down = lvl.plate_down.get((c, r))
                col = (90, 98, 126) if down else (140, 148, 178)
                pygame.draw.rect(surf, col, (x + 12, fy - (6 if down else 9), 40, 3))
            if ch == '^':
                k = lvl.spike_up.get((c, r), 0)
                for i in range(5):
                    sx = x + 10 + i * 11
                    pygame.draw.rect(surf, (30, 30, 40), (sx - 2, fy - 3, 5, 2))
                    if k > 0:
                        pygame.draw.polygon(surf, (196, 200, 214), [(sx - 3, fy - 2), (sx + 3, fy - 2), (sx, fy - 2 - 22 * k)])
            if (c, r) in lvl.rubble:
                for i, (dx, w) in enumerate(((8, 9), (20, 6), (31, 11), (46, 7))):
                    pygame.draw.rect(surf, (96, 104, 134), (x + dx, fy - 5 - (i % 2) * 2, w, 4 + (i % 2) * 2))
            if (c, r) in lvl.potions:
                big = lvl.potions[(c, r)] == 'big'
                px, py = x + 40, fy - 7
                col = (230, 190, 60) if big else (220, 40, 40)
                pygame.draw.rect(surf, (200, 200, 220), (px - 2, py - 13, 4, 6))
                pygame.draw.circle(surf, col, (px, py - 3), 6 if big else 5)
                if (frame // 12) % 3 == 0:
                    pygame.draw.circle(surf, (255, 255, 255), (px - 1, py - 5), 1)


def draw_gates(surf, lvl, ox, oy):
    for (c, r), op in lvl.gates.items():
        gx = c * TW + 40 - ox
        top = r * TH - oy
        bottom = int(FS(r) - oy - op * 100)
        if bottom <= top:
            continue
        pygame.draw.rect(surf, (40, 40, 50), (gx - 7, top, 14, 4))
        for bx in (gx - 6, gx - 2, gx + 2, gx + 6):
            pygame.draw.line(surf, (70, 72, 86), (bx, top), (bx, bottom), 2)
        for yy in range(bottom - 2, top, -12):
            pygame.draw.line(surf, (92, 94, 110), (gx - 7, yy), (gx + 7, yy), 2)
        for bx in (gx - 6, gx - 2, gx + 2, gx + 6):
            pygame.draw.line(surf, (140, 140, 156), (bx, bottom - 4), (bx, bottom))


# --------------------------------------------------------------------- game
class Inp:
    def __init__(self):
        self.held, self.pressed, self.special = set(), set(), set()

    def dir(self):
        return ('R' in self.held) - ('L' in self.held)


class Game:
    def __init__(self):
        self.snd = Sound()
        self.A = Assets()
        self.mode = 'title'
        self.frame = 0
        self.level = None
        self.guards = []
        self.msg, self.msg_t = '', 0
        self.paused = False
        self.title_level = Level(0)
        self.title_bg = build_bg(self.title_level)
        self.saved_hp = (3, 3)
        self.time_left = TOTAL_TIME
        self.save = read_save()

    def show_msg(self, text, frames=150):
        self.msg, self.msg_t = text, frames

    def time_text(self):
        f = max(0, self.time_left)
        if f < 60 * FPS:
            return f"{math.ceil(f / FPS)} SECONDS LEFT"
        m = math.ceil(f / (60 * FPS))
        return f"{m} MINUTE{'S' if m != 1 else ''} LEFT"

    def new_game(self):
        self.time_left = TOTAL_TIME
        self.saved_hp = (3, 3)
        self.load(0)

    def continue_game(self):
        sv = self.save
        self.time_left = sv['time_left']
        self.saved_hp = (sv['hp'], sv['maxhp'])
        self.load(sv['level'])

    def load(self, idx):
        self.level_idx = idx
        self.level = Level(idx)
        self.bg = build_bg(self.level)
        c, r = self.level.start
        self.player = Player(self, c * TW + 32, FS(r), 1)
        self.player.hp, self.player.maxhp = self.saved_hp
        self.guards = []
        for gc, gr, skill in self.level.guard_spawns:
            gx = gc * TW + 32
            self.guards.append(Guard(self, gx, FS(gr), 1 if self.player.x > gx else -1, skill))
        self.mode = 'play'
        self.death_t = 0
        self.fade_in = 40
        self.fade_out = 0
        self.paused = False
        self.show_msg(f"LEVEL {idx + 1}  -  {self.level.spec['title'].upper()}", 200)
        self.next_time_msg = True
        self.snd.play('jingle')

    # ---- update
    def update(self, inp):
        self.frame += 1
        sp = inp.special
        if self.mode == 'title':
            if 'ENTER' in sp:
                if self.save:
                    self.continue_game()
                else:
                    self.new_game()
            elif 'NEW' in sp:
                self.new_game()
            elif 'ESC' in sp:
                return 'quit'
            return
        if self.mode in ('win', 'over'):
            if 'ENTER' in sp or 'ESC' in sp:
                self.save = read_save()
                self.mode = 'title'
            return
        # play
        if 'TITLE' in sp:
            self.save = read_save()
            self.mode = 'title'
            return
        if 'ESC' in sp:
            self.paused = not self.paused
        if self.paused:
            return
        if 'RESTART' in sp:
            self.load(self.level_idx)
            return
        if 'SPACE' in sp:
            self.show_msg(self.time_text(), 150)
        p = self.player
        self.time_left -= 1
        if self.time_left <= 0:
            self.mode = 'over'
            self.snd.play('die')
            return
        if self.time_left % (60 * FPS) == 0 and self.time_left <= 5 * 60 * FPS:
            self.show_msg(self.time_text(), 180)
        if self.msg_t > 0:
            self.msg_t -= 1
            if self.msg_t == 0 and self.next_time_msg:
                self.next_time_msg = False
                self.show_msg(self.time_text(), 150)
        if self.fade_in > 0:
            self.fade_in -= 1
        if self.fade_out > 0:
            self.fade_out += 1
            if self.fade_out > 45:
                self.saved_hp = (p.hp, p.maxhp)
                if self.level_idx + 1 < len(LEVELS):
                    write_save(self.level_idx + 1, p.hp, p.maxhp, self.time_left)
                    self.load(self.level_idx + 1)
                else:
                    clear_save()
                    self.save = None
                    self.mode = 'win'
                    self.snd.play('win')
            return
        p.update(inp)
        for g in self.guards:
            g.update()
        occ = set()
        if p.state in GROUNDED:
            occ.add((p.col(), p.row()))
        for g in self.guards:
            if g.alive:
                occ.add((g.col(), g.row()))
        self.level.update(self, occ)
        if p.exited and self.fade_out == 0:
            self.fade_out = 1
        if not p.alive:
            self.death_t += 1
            if self.death_t == 70:          # drop the level title / time line: the prompt takes over
                self.msg_t, self.next_time_msg = 0, False
            if self.death_t > 70 and 'ENTER' in sp:
                self.load(self.level_idx)

    # ---- draw
    def camera(self):
        p = self.player
        rx = clamp(int(p.x // W), 0, self.level.cols // RC - 1)
        ry = clamp(int((p.y - 1) // VIEW_H), 0, self.level.rows // RR - 1)
        return rx, ry

    def draw_world(self, surf, lvl, bg, rx, ry, actors):
        ox, oy = rx * W, ry * VIEW_H
        surf.blit(bg, (0, 0), pygame.Rect(ox, oy, W, VIEW_H))
        draw_cells(surf, lvl, ox, oy, rx * RC, ry * RR, self.frame, self.A)
        for a, pal, sword in actors:
            draw_actor(surf, a, ox, oy, pal, sword)
        for d in lvl.debris:
            pygame.draw.rect(surf, (112, 122, 154), (d['x'] - 30 - ox, d['y'] - 6 - oy, 60, 8))
            pygame.draw.rect(surf, (62, 70, 96), (d['x'] - 30 - ox, d['y'] + 2 - oy, 60, 5))
        draw_gates(surf, lvl, ox, oy)

    def draw(self, surf):
        A = self.A
        surf.fill((0, 0, 0))
        if self.mode == 'title':
            self.draw_title(surf)
            return
        if self.mode in ('win', 'over'):
            self.draw_end(surf)
            return
        lvl, p = self.level, self.player
        rx, ry = self.camera()
        actors = []
        for g in self.guards:
            actors.append((g, GUARD_PALS[g.skill], g.alive))
        if not (p.state == 'enter' and p.t > 40):
            actors.append((p, FILIP_PAL, p.state in SWORD_STATES))
        self.draw_world(surf, lvl, self.bg, rx, ry, actors)
        # HUD
        pygame.draw.rect(surf, (0, 0, 0), (0, VIEW_H, W, H - VIEW_H))
        flash = p.hp == 1 and (self.frame // 15) % 2
        for i in range(p.maxhp):
            x = 6 + i * 14
            pts = [(x, H - 5), (x + 11, H - 5), (x + 5.5, H - 17)]
            if i < p.hp and not flash:
                pygame.draw.polygon(surf, (225, 32, 32), pts)
            else:
                pygame.draw.polygon(surf, (120, 24, 24), pts, 1)
        foe = p.foe(320) if p.alive else None
        if foe:
            for i in range(foe.hp):
                x = W - 18 - i * 14
                pygame.draw.polygon(surf, GUARD_PALS[foe.skill]['hat'], [(x, H - 5), (x + 11, H - 5), (x + 5.5, H - 17)])
        msg = self.hud_message()
        if msg:
            t = A.font.render(msg, True, (235, 235, 235))
            surf.blit(t, (W // 2 - t.get_width() // 2, VIEW_H + 4))
        if self.paused:
            self.center_text(surf, "PAUSED", A.mid, VIEW_H // 2, (240, 220, 160))
        k = 0
        if self.fade_in > 0:
            k = self.fade_in / 40
        if self.fade_out > 0:
            k = min(1, self.fade_out / 45)
        if k > 0:
            ov = pygame.Surface((W, VIEW_H))
            ov.fill((0, 0, 0))
            ov.set_alpha(int(255 * k))
            surf.blit(ov, (0, 0))

    def hud_message(self):
        """Text for the status line. Once Filip is dead the ENTER prompt stays up whenever
        nothing else is being shown, so another message (time left) cannot hide it for good."""
        if self.msg_t > 0:
            return self.msg
        if not self.player.alive and self.death_t >= 70:
            return "Press ENTER to try again"
        return None

    def center_text(self, surf, text, font, y, col, shadow=True):
        if shadow:
            s = font.render(text, True, (0, 0, 0))
            surf.blit(s, (W // 2 - s.get_width() // 2 + 2, y + 2))
        t = font.render(text, True, col)
        surf.blit(t, (W // 2 - t.get_width() // 2, y))

    def draw_title(self, surf):
        A = self.A
        self.draw_world(surf, self.title_level, self.title_bg, 0, 0, [])
        ov = pygame.Surface((W, H))
        ov.fill((0, 0, 0))
        ov.set_alpha(150)
        surf.blit(ov, (0, 0))
        self.center_text(surf, "FILIP OF PERSIA", A.big, 48, (232, 190, 92))
        self.center_text(surf, "Escape the dungeons of the vizier Zahhak", A.font, 112, (210, 210, 220))
        self.center_text(surf, "before the hourglass runs out.", A.font, 132, (210, 210, 220))
        lines = [
            "Left / Right - run          Shift + Left / Right - careful step",
            "Up - jump up / climb        Up + Left / Right - jump forward",
            "Run + Up - running jump     Down - crouch / climb down / let go",
            "Shift - grab ledge, drink potion, strike    Up - block (in a fight)",
            "Space - time left   Esc - pause   Ctrl+A - restart level   F11 - fullscreen",
        ]
        for i, ln in enumerate(lines):
            self.center_text(surf, ln, A.small, 196 + i * 20, (170, 176, 200), shadow=False)
        if self.save:
            sv = self.save
            mins = math.ceil(sv['time_left'] / (60 * FPS))
            if (self.frame // 30) % 2 == 0:
                self.center_text(surf, f"Press ENTER to continue from level {sv['level'] + 1}", A.mid, 318,
                                 (240, 230, 200))
            self.center_text(surf, f"{LEVELS[sv['level']]['title']}  -  {mins} min left  -  N: new game",
                             A.small, 350, (170, 176, 200), shadow=False)
        elif (self.frame // 30) % 2 == 0:
            self.center_text(surf, "Press ENTER to begin", A.mid, 330, (240, 230, 200))

    def draw_end(self, surf):
        A = self.A
        if self.mode == 'win':
            used = (TOTAL_TIME - self.time_left) / FPS
            self.center_text(surf, "FREEDOM!", A.big, 100, (232, 190, 92))
            self.center_text(surf, "Filip escaped the dungeons of Zahhak", A.font, 190, (220, 220, 230))
            self.center_text(surf, f"in {int(used // 60)} min {int(used % 60)} s.", A.font, 214, (220, 220, 230))
        else:
            self.center_text(surf, "TIME IS UP", A.big, 100, (200, 60, 60))
            self.center_text(surf, "The hourglass is empty.", A.font, 190, (220, 220, 230))
        self.center_text(surf, "Press ENTER", A.mid, 300, (240, 230, 200))


KEYMAP = {
    pygame.K_LEFT: 'L', pygame.K_RIGHT: 'R', pygame.K_UP: 'U', pygame.K_DOWN: 'D',
    pygame.K_LSHIFT: 'SH', pygame.K_RSHIFT: 'SH',
    pygame.K_KP4: 'L', pygame.K_KP6: 'R', pygame.K_KP8: 'U', pygame.K_KP2: 'D',
}


def main():
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    try:
        screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
    except pygame.error:
        screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Filip of Persia")
    clock = pygame.time.Clock()
    game = Game()
    inp = Inp()
    running = True
    while running:
        inp.pressed.clear()
        inp.special.clear()
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                ctrl = e.mod & pygame.KMOD_CTRL
                if e.key in KEYMAP and not ctrl:
                    inp.pressed.add(KEYMAP[e.key])
                if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    if e.mod & pygame.KMOD_ALT:
                        pygame.display.toggle_fullscreen()
                    else:
                        inp.special.add('ENTER')
                elif e.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                elif e.key == pygame.K_ESCAPE:
                    inp.special.add('ESC')
                elif e.key == pygame.K_n and not ctrl:
                    inp.special.add('NEW')
                elif e.key == pygame.K_SPACE:
                    inp.special.add('SPACE')
                elif e.key == pygame.K_a and ctrl:
                    inp.special.add('RESTART')
                elif e.key == pygame.K_r and ctrl:
                    inp.special.add('TITLE')
                elif e.key == pygame.K_q and (ctrl or e.mod & pygame.KMOD_META):
                    running = False
        keys = pygame.key.get_pressed()
        inp.held = {v for k, v in KEYMAP.items() if keys[k]}
        if game.update(inp) == 'quit':
            running = False
        game.draw(screen)
        pygame.display.flip()
        clock.tick(FPS)
    pygame.quit()


if __name__ == '__main__':
    main()
