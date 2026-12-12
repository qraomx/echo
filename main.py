#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ECHO - the dark listens.

A blind creature in a lightless trench. Every cry paints the world for a
heartbeat, and every cry tells the hunters exactly where you are.

Python 3.10+ / pygame-ce.  Single file, no external assets.
"""

import array
import math
import os
import random
import sys
from pathlib import Path

import pygame

# --------------------------------------------------------------------------- #
#  Setup / constants
# --------------------------------------------------------------------------- #
W, H = 1280, 720
FPS = 60
VERSION = "1.1.1"

C_BG = (3, 5, 8)
C_ECHO = (92, 232, 214)
C_ECHO_DIM = (40, 104, 100)
C_PLAYER = (168, 255, 238)
C_PLANK = (168, 255, 148)
C_BLOOD = (255, 74, 64)
C_UI = (128, 208, 198)
C_ROCK = (13, 30, 33)
C_ROCK_EDGE = (46, 120, 114)

PULSE_COST = 0.30
PULSE_SPEED = 780.0
PULSE_MAX = 1080.0
PULSE_WIDTH = 4.0          # front thickness used for revealing objects
REVEAL_TIME = 1.45
DASH_COST = 0.22
DASH_SPEED = 580.0
DASH_CD = 0.9

REGEN_IDLE = 0.115
REGEN_MOVE = 0.028

MAX_HUNTERS = 8

STATE_TITLE = "title"
STATE_PLAY = "play"
STATE_DYING = "dying"
STATE_DEAD = "dead"
STATE_LEVEL = "level"
STATE_BOSS_DOWN = "bossdown"
STATE_WIN = "win"

TITLE = "ECHO"

# Five dives. Levels 1-4 ask for plankton and survival, level 5 is the boss.
LEVELS = [
    dict(name="THE SHELF", quota=9, hunters=("listener",), boss=False),
    dict(name="THE GULLY", quota=12, hunters=("listener", "dasher"), boss=False),
    dict(name="THE MAW", quota=15, hunters=("listener", "dasher", "listener"), boss=False),
    dict(name="THE PIT", quota=18, hunters=("dasher", "listener", "dasher", "listener"), boss=False),
    dict(name="LEVIATHAN", quota=0, hunters=("listener",), boss=True),
]
BOSS_HP = 3
BOSS_PLANKTON = 6



def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


def dist(x1, y1, x2, y2):
    return math.hypot(x2 - x1, y2 - y1)


def dim(col, a):
    a = 0.0 if a < 0 else 1.0 if a > 1 else a
    return (int(col[0] * a), int(col[1] * a), int(col[2] * a))


def scale_col(col, a):
    return dim(col, a)


# --------------------------------------------------------------------------- #
#  Score file
# --------------------------------------------------------------------------- #
def score_dir():
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME")
    if base:
        p = Path(base) / "Echo"
    else:
        p = Path.home() / ".local" / "share" / "echo"
    try:
        p.mkdir(parents=True, exist_ok=True)
        return p
    except OSError:
        return Path(__file__).resolve().parent


def load_best():
    try:
        return int((score_dir() / "highscore.txt").read_text().strip())
    except Exception:
        return 0


def save_best(value):
    try:
        (score_dir() / "highscore.txt").write_text(str(int(value)))
    except Exception:
        pass


# --------------------------------------------------------------------------- #
#  Pixel font (5x7, uppercase only)
# --------------------------------------------------------------------------- #
_GLYPHS = {
    " ": ["     "] * 7,
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#...#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    ":": [".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", "..#..", "..#.."],
    ",": [".....", ".....", ".....", ".....", "..#..", "..#..", ".#..."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."],
    "%": ["##..#", "##..#", "...#.", "..#..", ".#...", "#..##", "#..##"],
    "'": ["..#..", "..#..", ".....", ".....", ".....", ".....", "....."],
}


class PixelFont:
    """Crisp blocky font which renders()/size() like a pygame Font."""

    def __init__(self, scale):
        self.scale = max(1, int(scale))

    def render(self, text, antialias, color):
        text = str(text).upper()
        s = self.scale
        adv = 5 * s + 1
        w = max(1, len(text) * adv - 1)
        h = 7 * s
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        x = 0
        for ch in text:
            g = _GLYPHS.get(ch, _GLYPHS[" "])
            for ry, row in enumerate(g):
                for rx, c in enumerate(row):
                    if c == "#":
                        surf.fill(color, (x + rx * s, ry * s, s, s))
            x += adv
        return surf

    def size(self, text):
        text = str(text).upper()
        return (max(1, len(text) * (5 * self.scale + 1) - 1), 7 * self.scale)


# --------------------------------------------------------------------------- #
#  Audio synthesis (no asset files)
# --------------------------------------------------------------------------- #
SR = 44100


def _to_sound(samples, gain=1.0):
    buf = array.array("h", (int(clamp(s * gain, -1.0, 1.0) * 32767) for s in samples))
    try:
        return pygame.mixer.Sound(buffer=buf.tobytes())
    except Exception:
        return None


def synth_drone():
    """Seamless 4 s deep-water drone."""
    n = SR * 4
    out = []
    for i in range(n):
        t = i / SR
        s = (0.50 * math.sin(2 * math.pi * 55.0 * t)
             + 0.27 * math.sin(2 * math.pi * 82.5 * t + 0.4)
             + 0.16 * math.sin(2 * math.pi * 41.25 * t + 1.2)
             + 0.05 * math.sin(2 * math.pi * 110.0 * t + 2.1))
        env = 0.55 + 0.45 * math.sin(2 * math.pi * 0.25 * t)
        out.append(s * env * 0.22)
    return _to_sound(out)


def synth_ping(vol=0.34):
    """Sonar ping with two baked-in echoes."""
    total = int(SR * 0.95)
    out = [0.0] * total

    def ping(start, length, f0, f1, gain):
        n = int(SR * length)
        phase = 0.0
        for i in range(n):
            t = i / n
            f = lerp(f0, f1, t)
            phase += 2 * math.pi * f / SR
            env = (min(1.0, t * 28.0) ** 0.4) * (1.0 - t) ** 2.3
            idx = int(start * SR) + i
            if idx < total:
                out[idx] += math.sin(phase) * env * gain

    ping(0.0, 0.30, 980, 430, 0.60)
    ping(0.20, 0.26, 980, 430, 0.24)
    ping(0.42, 0.30, 980, 430, 0.10)
    return _to_sound(out, vol)


def synth_pick():
    out = []
    for start, f0, f1, dur, gain in ((0.0, 720, 1180, 0.055, 0.5),
                                     (0.055, 1180, 1640, 0.07, 0.35)):
        n = int(SR * dur)
        phase = 0.0
        for i in range(n):
            t = i / n
            phase += 2 * math.pi * lerp(f0, f1, t) / SR
            env = math.sin(math.pi * t) ** 0.7
            out.append(math.sin(phase) * env * gain)
    return _to_sound(out, 0.6)


def synth_heartbeat():
    out = []
    for start, f, dur, gain in ((0.0, 66, 0.13, 0.9), (0.14, 54, 0.11, 0.62)):
        n = int(SR * dur)
        phase = 0.0
        seg = []
        for i in range(n):
            t = i / n
            phase += 2 * math.pi * f * (1.0 - 0.25 * t) / SR
            env = (1.0 - t) ** 3.0
            seg.append(math.sin(phase) * env * gain)
        while len(out) < int(start * SR):
            out.append(0.0)
        out.extend(seg)
    return _to_sound(out, 0.5)


def synth_dash():
    n = int(SR * 0.24)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / n
        phase += 2 * math.pi * lerp(330, 90, t) / SR
        env = (1.0 - t) ** 2.4
        noise = random.uniform(-1.0, 1.0) * 0.5
        out.append((math.sin(phase) * 0.5 + noise) * env)
    return _to_sound(out, 0.5)


def synth_death():
    n = int(SR * 1.25)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / n
        phase += 2 * math.pi * lerp(150, 34, t ** 0.7) / SR
        env = (1.0 - t) ** 1.3
        growl = math.sin(phase) * 0.55 + math.sin(phase * 2.01) * 0.25
        noise = random.uniform(-1.0, 1.0) * math.exp(-9.0 * t) * 0.5
        out.append((growl + noise) * env)
    return _to_sound(out, 0.75)


def synth_depth():
    n = int(SR * 0.8)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / n
        phase += 2 * math.pi * lerp(78, 44, t) / SR
        env = (1.0 - t) ** 1.6
        wob = 0.7 + 0.3 * math.sin(2 * math.pi * 6.0 * t)
        out.append(math.sin(phase) * env * wob)
    return _to_sound(out, 0.5)


def synth_thud():
    n = int(SR * 0.13)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / n
        phase += 2 * math.pi * lerp(110, 46, t) / SR
        env = (1.0 - t) ** 3.0
        out.append((math.sin(phase) + random.uniform(-1, 1) * 0.25) * env)
    return _to_sound(out, 0.45)


def synth_empty():
    n = int(SR * 0.06)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / n
        phase += 2 * math.pi * 190 / SR
        out.append(math.sin(phase) * (1.0 - t) ** 2.0)
    return _to_sound(out, 0.25)


def synth_roar():
    n = int(SR * 1.1)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / n
        f = lerp(74.0, 36.0, t ** 0.8)
        phase += 2 * math.pi * f / SR
        env = min(1.0, t * 14.0) * (1.0 - t) ** 0.8
        saw = ((phase / (2 * math.pi)) % 1.0) * 2.0 - 1.0
        s = saw * 0.55 + math.sin(phase * 0.5) * 0.35 + random.uniform(-1, 1) * 0.10
        out.append(s * env)
    return _to_sound(out, 0.65)


def synth_shatter():
    n = int(SR * 0.75)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / n
        phase += 2 * math.pi * lerp(1250, 420, t) / SR
        env = math.exp(-4.5 * t)
        s = math.sin(phase) * 0.35 + random.uniform(-1, 1) * 0.75 * math.exp(-9.0 * t)
        out.append(s * env)
    return _to_sound(out, 0.65)


def synth_win():
    total = int(SR * 1.9)
    out = [0.0] * total
    for freq, start, dur in ((392.0, 0.0, 0.36), (523.25, 0.20, 0.36),
                             (659.25, 0.40, 0.36), (783.99, 0.60, 1.1)):
        n = int(SR * dur)
        phase = 0.0
        for i in range(n):
            t = i / n
            phase += 2 * math.pi * freq / SR
            env = min(1.0, t * 26.0) * (1.0 - t) ** 1.4
            s = (math.sin(phase) + 0.32 * math.sin(phase * 2.0)) * env
            idx = int(start * SR) + i
            if idx < total:
                out[idx] += s * 0.42
    return _to_sound(out, 0.55)



class Audio:
    def __init__(self):
        self.ok = pygame.mixer.get_init() is not None
        self.sounds = {}
        if not self.ok:
            return
        pygame.mixer.set_num_channels(16)
        try:
            self.sounds = {
                "drone": synth_drone(),
                "ping": synth_ping(),
                "pick": synth_pick(),
                "heart": synth_heartbeat(),
                "dash": synth_dash(),
                "death": synth_death(),
                "depth": synth_depth(),
                "thud": synth_thud(),
                "empty": synth_empty(),
                "roar": synth_roar(),
                "shatter": synth_shatter(),
                "win": synth_win(),
            }
            drone = self.sounds.get("drone")
            if drone:
                ch = pygame.mixer.Channel(0)
                ch.set_volume(0.55)
                ch.play(drone, loops=-1)
        except Exception:
            self.ok = False

    def play(self, name, vol=1.0):
        s = self.sounds.get(name)
        if s is not None and self.ok:
            try:
                s.set_volume(vol)
                s.play()
            except Exception:
                pass


# --------------------------------------------------------------------------- #
#  Small visual entities
# --------------------------------------------------------------------------- #
class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max", "r", "col")

    def __init__(self, x, y, vx, vy, life, r, col):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.life = self.max = life
        self.r = r
        self.col = col

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= math.exp(-2.2 * dt)
        self.vy *= math.exp(-2.2 * dt)
        self.life -= dt
        return self.life > 0

    def draw(self, surf, ox=0, oy=0):
        a = clamp(self.life / self.max, 0.0, 1.0)
        rr = max(1, int(self.r * (0.4 + 0.6 * a)))
        pygame.draw.circle(surf, dim(self.col, a), (int(self.x + ox), int(self.y + oy)), rr)


class FloatText:
    __slots__ = ("text", "x", "y", "life", "max", "col", "size")

    def __init__(self, text, x, y, col, size=2, life=1.1):
        self.text = text
        self.x, self.y = x, y
        self.col = col
        self.size = size
        self.life = self.max = life

    def update(self, dt):
        self.y -= 26 * dt
        self.life -= dt
        return self.life > 0

    def draw(self, surf, font):
        a = clamp(self.life / self.max, 0, 1)
        img = font.render(self.text, False, dim(self.col, a))
        surf.blit(img, (int(self.x - img.get_width() / 2), int(self.y)))


class Pulse:
    __slots__ = ("x", "y", "r", "prev")

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.r = 0.0
        self.prev = 0.0

    def update(self, dt):
        self.prev = self.r
        self.r += PULSE_SPEED * dt

    def alive(self):
        return self.r < PULSE_MAX

    def crossed(self, x, y, pad=8.0):
        d = dist(self.x, self.y, x, y)
        return self.prev - pad <= d <= self.r + pad

    def draw(self, surf, ox=0, oy=0):
        t = clamp(self.r / PULSE_MAX, 0, 1)
        a = (1.0 - t) ** 1.4
        cx, cy = int(self.x + ox), int(self.y + oy)
        rr = int(self.r)
        if rr > 2:
            pygame.draw.circle(surf, dim(C_ECHO, 0.55 * a), (cx, cy), rr, 2)
            pygame.draw.circle(surf, dim(C_ECHO, 0.22 * a), (cx, cy), max(1, rr - 9), 1)
            pygame.draw.circle(surf, dim(C_ECHO, 0.10 * a), (cx, cy), max(1, rr - 24), 1)


# --------------------------------------------------------------------------- #
#  World objects
# --------------------------------------------------------------------------- #
class Rock:
    def __init__(self, x, y, r):
        self.x, self.y, self.r = x, y, r
        self.lit = 0.0
        n = random.randint(7, 11)
        self.pts = []
        for i in range(n):
            ang = i / n * math.tau + random.uniform(-0.12, 0.12)
            rad = r * random.uniform(0.74, 1.16)
            self.pts.append((x + math.cos(ang) * rad, y + math.sin(ang) * rad))
        self.cracks = []
        for _ in range(random.randint(1, 3)):
            ang = random.uniform(0, math.tau)
            l1 = r * random.uniform(0.15, 0.4)
            l2 = l1 + r * random.uniform(0.25, 0.5)
            self.cracks.append((
                (x + math.cos(ang) * l1, y + math.sin(ang) * l1),
                (x + math.cos(ang) * l2, y + math.sin(ang) * l2),
            ))

    def collide_radius(self):
        return self.r * 0.78

    def update(self, dt):
        if self.lit > 0:
            self.lit = max(0.0, self.lit - dt / REVEAL_TIME)

    def draw(self, surf, ox=0, oy=0):
        a = self.lit
        if a <= 0.015:
            return
        pts = [(px + ox, py + oy) for px, py in self.pts]
        pygame.draw.polygon(surf, dim(C_ROCK, a), pts)
        pygame.draw.polygon(surf, dim(C_ROCK_EDGE, a * 1.15), pts, 2)
        for (x1, y1), (x2, y2) in self.cracks:
            pygame.draw.line(surf, dim(C_ECHO_DIM, a * 0.7),
                             (x1 + ox, y1 + oy), (x2 + ox, y2 + oy), 1)


class Plankton:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.r = random.uniform(3.2, 5.0)
        self.phase = random.uniform(0, math.tau)
        self.lit = 0.0
        self.alive = True

    def update(self, dt):
        if self.lit > 0:
            self.lit = max(0.0, self.lit - dt / REVEAL_TIME)

    def draw(self, surf, ox=0, oy=0, t=0.0):
        pulse = 0.5 + 0.5 * math.sin(t * 2.4 + self.phase)
        a = max(self.lit, 0.095 + 0.04 * pulse)
        x, y = self.x + ox, self.y + oy
        if self.lit > 0.03:
            pygame.draw.circle(surf, dim(C_PLANK, self.lit * 0.30), (int(x), int(y)), 13)
            pygame.draw.circle(surf, dim(C_PLANK, self.lit * 0.60), (int(x), int(y)), 6)
        pygame.draw.circle(surf, dim(C_PLANK, a), (int(x), int(y)), max(1, int(self.r * 0.65)))


class Hunter:
    def __init__(self, x, y, kind, speed_scale=1.0):
        self.kind = kind
        self.x, self.y = x, y
        self.r = 13.0 if kind == "listener" else 11.0
        self.base = (52.0 if kind == "listener" else 76.0) * speed_scale
        self.vx = self.vy = 0.0
        self.state = "wander"
        self.tx, self.ty = x, y
        self.timer = 0.0
        self.charge_cd = 0.0
        self.lit = 0.0
        self.phase = random.uniform(0, math.tau)
        self.angle = random.uniform(0, math.tau)

    def update(self, dt, game):
        if self.lit > 0:
            self.lit = max(0.0, self.lit - dt / REVEAL_TIME)
        self.charge_cd = max(0.0, self.charge_cd - dt)
        self.timer -= dt

        seeking = self.state == "seek"
        charging = self.state == "charge"
        if seeking or charging:
            d = dist(self.x, self.y, self.tx, self.ty)
            if d < 7.0:
                self.state = "wander"
                self.timer = 0.0
            else:
                spd = self.base * (3.0 if charging else 1.75)
                want_x = (self.tx - self.x) / d * spd
                want_y = (self.ty - self.y) / d * spd
                self._steer(want_x, want_y, dt, 5.0)
        else:
            if self.timer <= 0 or dist(self.x, self.y, self.tx, self.ty) < 12:
                self.tx, self.ty = game.rand_free_point()
                self.timer = random.uniform(2.2, 4.6)
            d = dist(self.x, self.y, self.tx, self.ty)
            if d > 1:
                spd = self.base * 0.55
                self._steer((self.tx - self.x) / d * spd,
                            (self.ty - self.y) / d * spd, dt, 3.0)

        self.x += self.vx * dt
        self.y += self.vy * dt
        speed = math.hypot(self.vx, self.vy)
        if speed > 6:
            self.angle = math.atan2(self.vy, self.vx)
        self._collide(game)

    def _steer(self, wx, wy, dt, k):
        f = 1.0 - math.exp(-k * dt)
        self.vx += (wx - self.vx) * f
        self.vy += (wy - self.vy) * f

    def _collide(self, game):
        for rock in game.rocks:
            rr = rock.collide_radius() + self.r * 0.75
            dx, dy = self.x - rock.x, self.y - rock.y
            d = math.hypot(dx, dy)
            if 0 < d < rr:
                push = rr - d
                self.x += dx / d * push
                self.y += dy / d * push
                self.vx *= 0.5
                self.vy *= 0.5
        self.x = clamp(self.x, 18, W - 18)
        self.y = clamp(self.y, 18, H - 18)

    def hear(self, x, y):
        if self.kind == "listener":
            if dist(self.x, self.y, x, y) < 720:
                self.tx = x + random.uniform(-55, 55)
                self.ty = y + random.uniform(-55, 55)
                self.state = "seek"
        else:
            if self.charge_cd <= 0 and dist(self.x, self.y, x, y) < 440:
                self.tx, self.ty = x, y
                self.state = "charge"
                self.charge_cd = 2.4

    def draw(self, surf, ox=0, oy=0, t=0.0):
        a = self.lit
        if a <= 0.02:
            return
        x, y = self.x + ox, self.y + oy
        ca, sa = math.cos(self.angle), math.sin(self.angle)
        reddish = (215, 58, 50)
        if self.kind == "listener":
            body = (16, 7, 8)
            edge = reddish
            pygame.draw.ellipse(surf, dim(body, a),
                                pygame.Rect(int(x - 15), int(y - 10), 30, 20))
            pygame.draw.ellipse(surf, dim(edge, a),
                                pygame.Rect(int(x - 15), int(y - 10), 30, 20), 2)
            for i in range(6):
                ang = i / 6 * math.tau + math.sin(t * 3.0 + self.phase) * 0.25
                r1, r2 = 12, 20
                pygame.draw.line(surf, dim(edge, a * 0.55),
                                 (x + math.cos(ang) * r1, y + math.sin(ang) * r1),
                                 (x + math.cos(ang) * r2, y + math.sin(ang) * r2), 1)
            for s in (-5, 5):
                pygame.draw.circle(surf, dim((255, 120, 100), a),
                                   (int(x + ca * 7 - sa * s * 0.6),
                                    int(y + sa * 7 + ca * s * 0.6)), 2)
        else:
            body = [(16, 30, 7), (12, 7, 8)]
            nose = (x + ca * 16, y + sa * 16)
            left = (x - ca * 11 - sa * 10, y - sa * 11 + ca * 10)
            right = (x - ca * 11 + sa * 10, y - sa * 11 - ca * 10)
            tail = (x - ca * 20, y - sa * 20)
            pygame.draw.polygon(surf, dim(body[1], a), [nose, left, tail, right])
            pygame.draw.polygon(surf, dim(reddish, a), [nose, left, tail, right], 2)
            pygame.draw.line(surf, dim(reddish, a * 0.8),
                             (nose[0], nose[1]), (tail[0], tail[1]), 2)
            for s in (-4, 4):
                pygame.draw.circle(surf, dim((255, 140, 110), a),
                                   (int(nose[0] - ca * 4 - sa * s * 0.4),
                                    int(nose[1] - sa * 4 + ca * s * 0.4)), 2)


class Spike:
    """A crystal fang. Lure the Leviathan into it to break it."""

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.r = 26.0
        self.alive = True
        self.lit = 0.0
        self.hit = 0.0
        self.tris = []
        for i in range(3):
            ang = i / 3 * math.tau + random.uniform(-0.35, 0.35)
            tip = (x + math.cos(ang) * self.r * 1.15, y + math.sin(ang) * self.r * 1.15)
            b1 = (x + math.cos(ang + 1.85) * self.r * 0.5,
                  y + math.sin(ang + 1.85) * self.r * 0.5)
            b2 = (x + math.cos(ang - 1.85) * self.r * 0.5,
                  y + math.sin(ang - 1.85) * self.r * 0.5)
            self.tris.append((tip, b1, b2))

    def update(self, dt):
        if self.lit > 0:
            self.lit = max(0.0, self.lit - dt / REVEAL_TIME)
        if self.hit > 0:
            self.hit = max(0.0, self.hit - dt / 1.2)

    def draw(self, surf, ox=0, oy=0):
        if self.alive:
            a = self.lit
            if a <= 0.02:
                return
            pygame.draw.circle(surf, dim((120, 100, 200), a * 0.18),
                               (int(self.x + ox), int(self.y + oy)), 34)
            for tip, b1, b2 in self.tris:
                pts = [(tip[0] + ox, tip[1] + oy),
                       (b1[0] + ox, b1[1] + oy),
                       (b2[0] + ox, b2[1] + oy)]
                pygame.draw.polygon(surf, (16, 13, 32), pts)
                pygame.draw.polygon(surf, dim((48, 38, 100), a), pts)
                pygame.draw.polygon(surf, dim((196, 180, 255), a), pts, 2)
                pygame.draw.circle(surf, dim((220, 210, 255), a * 0.8),
                                   (int(tip[0] + ox), int(tip[1] + oy)), 2)
        elif self.hit > 0:
            a = self.hit
            pygame.draw.circle(surf, dim((150, 130, 220), a * 0.45),
                               (int(self.x + ox), int(self.y + oy)), int(self.r * 0.9), 1)
            for tip, b1, b2 in self.tris:
                pts = [(tip[0] + ox, tip[1] + oy),
                       (b1[0] + ox, b1[1] + oy),
                       (b2[0] + ox, b2[1] + oy)]
                pygame.draw.polygon(surf, dim((90, 70, 140), a * 0.5), pts, 1)


class Leviathan:
    """Blind boss. Every pulse tells it where to charge - and spikes hurt it."""

    def __init__(self, x, y, hp=BOSS_HP):
        self.x, self.y = x, y
        self.r = 44.0
        self.hp = hp
        self.state = "roam"
        self.timer = 0.0
        self.tx, self.ty = x, y
        self.dx, self.dy = 1.0, 0.0
        self.angle = 0.0
        self.speed = 0.0
        self.charge_t = 0.0
        self.lit = 0.0
        self.hitflash = 0.0
        self.phase = random.uniform(0, math.tau)

    def segments(self):
        out = []
        dirx, diry = math.cos(self.angle), math.sin(self.angle)
        for i in range(7):
            out.append((self.x - dirx * self.r * 0.5 * i,
                        self.y - diry * self.r * 0.5 * i,
                        self.r * (0.96 - i * 0.095)))
        return out

    def hits_player(self, px, py, pr):
        for sx, sy, sr in self.segments():
            if dist(sx, sy, px, py) < sr * 0.66 + pr:
                return True
        return False

    def hear(self, x, y):
        if self.hp <= 0 or self.state in ("charge", "stun", "dead"):
            return False
        self.tx, self.ty = x, y
        self.state = "windup"
        self.timer = 1.35 - (BOSS_HP - self.hp) * 0.12
        return True

    def _seek(self, tx, ty, speed, dt):
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy)
        if d > 4:
            self.dx, self.dy = dx / d, dy / d
            self.angle = math.atan2(dy, dx)
            self.x += self.dx * speed * dt
            self.y += self.dy * speed * dt

    def update(self, dt, game):
        if self.lit > 0:
            self.lit = max(0.0, self.lit - dt / REVEAL_TIME)
        if self.hitflash > 0:
            self.hitflash = max(0.0, self.hitflash - dt * 2.2)

        if self.state == "dead":
            self.timer -= dt
            return

        if self.state == "roam":
            self.timer -= dt
            if self.timer <= 0:
                ang = random.uniform(0, math.tau)
                rad = random.uniform(90, 250)
                self.tx = clamp(W / 2 + math.cos(ang) * rad, 100, W - 100)
                self.ty = clamp(H / 2 + math.sin(ang) * rad, 100, H - 100)
                self.timer = random.uniform(3.0, 5.0)
            self._seek(self.tx, self.ty, 46.0, dt)
        elif self.state == "windup":
            self.timer -= dt
            ang = math.atan2(self.ty - self.y, self.tx - self.x)
            self.angle = ang
            self.dx, self.dy = math.cos(ang), math.sin(ang)
            if self.timer <= 0:
                self.state = "charge"
                self.charge_t = 1.7
                self.speed = 340.0 + (BOSS_HP - self.hp) * 60.0
                game.audio.play("roar", 0.9)
                game.shake = max(game.shake, 5.0)
        elif self.state == "charge":
            self.charge_t -= dt
            self.x += self.dx * self.speed * dt
            self.y += self.dy * self.speed * dt
            if random.random() < 0.7:
                game.particles.append(Particle(
                    self.x - self.dx * 30 + random.uniform(-18, 18),
                    self.y - self.dy * 30 + random.uniform(-18, 18),
                    -self.dx * 70 + random.uniform(-40, 40),
                    -self.dy * 70 + random.uniform(-40, 40),
                    random.uniform(0.3, 0.7), 3, (130, 52, 66)))
            for sp in game.spikes:
                if sp.alive and dist(self.x, self.y, sp.x, sp.y) < sp.r + self.r * 0.8:
                    sp.alive = False
                    sp.hit = 1.0
                    self.take_hit(game)
                    break
            if self.state == "charge" and (dist(self.x, self.y, self.tx, self.ty) < 30
                                           or self.charge_t <= 0):
                self.state = "stun"
                self.timer = 1.1
        elif self.state == "stun":
            self.timer -= dt
            if self.timer <= 0:
                self.state = "roam"
                self.timer = 0.0

        self.x = clamp(self.x, 150, W - 150)
        self.y = clamp(self.y, 140, H - 140)

    def take_hit(self, game):
        if self.hp <= 0:
            return
        self.hp -= 1
        self.hitflash = 1.0
        game.score += 100
        game.audio.play("shatter", 0.9)
        game.shake = max(game.shake, 8.0)
        for _ in range(26):
            ang = random.uniform(0, math.tau)
            game.particles.append(Particle(
                self.x, self.y,
                math.cos(ang) * random.uniform(80, 320),
                math.sin(ang) * random.uniform(80, 320),
                random.uniform(0.4, 1.0), 3, (195, 175, 255)))
        if self.hp <= 0:
            self.state = "dead"
            self.timer = 2.6
            game.on_boss_dead()
        else:
            self.state = "stun"
            self.timer = 2.0

    def draw(self, surf, ox=0, oy=0, t=0.0):
        a = max(self.lit,
                0.32 if self.state in ("charge", "windup") else 0.0,
                self.hitflash)
        if a <= 0.02:
            return
        if self.state == "dead":
            a *= clamp(self.timer / 2.6, 0.0, 1.0)
        x, y = self.x + ox, self.y + oy
        pygame.draw.circle(surf, dim((120, 20, 26), a * 0.10),
                           (int(x), int(y)), int(self.r * 1.7))
        dirx, diry = math.cos(self.angle), math.sin(self.angle)

        for sx, sy, sr in reversed(self.segments()):
            sx += ox
            sy += oy
            pygame.draw.circle(surf, dim((16, 8, 11), a), (int(sx), int(sy)), int(sr))
            pygame.draw.circle(surf, dim((192, 46, 48), a * 0.9), (int(sx), int(sy)), int(sr), 2)

        for side in (-1, 1):
            fin = [(x + dirx * 10 - diry * side * 20, y + diry * 10 + dirx * side * 20),
                   (x - dirx * 24 - diry * side * 54, y - diry * 24 + dirx * side * 54),
                   (x - dirx * 36, y - diry * 36)]
            pygame.draw.polygon(surf, dim((28, 10, 14), a), fin)
            pygame.draw.polygon(surf, dim((172, 40, 46), a * 0.7), fin, 1)

        for i in range(max(0, self.hp)):
            ex = x + dirx * 22 - diry * (i - 1) * 9
            ey = y + diry * 22 + dirx * (i - 1) * 9
            pygame.draw.circle(surf, dim((255, 170, 90), a), (int(ex), int(ey)), 3)
            pygame.draw.circle(surf, dim((255, 232, 170), a), (int(ex), int(ey)), 1)

        if self.state == "windup":
            pulse = 0.5 + 0.5 * math.sin(t * 14.0)
            tx, ty = self.tx + ox, self.ty + oy
            pygame.draw.circle(surf, dim(C_BLOOD, 0.22 + 0.35 * pulse),
                               (int(tx), int(ty)), 34, 2)
            pygame.draw.circle(surf, dim(C_BLOOD, 0.10 + 0.20 * pulse),
                               (int(tx), int(ty)), 12, 1)
            pygame.draw.line(surf, dim(C_BLOOD, 0.10), (x, y), (tx, ty), 1)


class Player:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.vx = self.vy = 0.0
        self.r = 9.0
        self.breath = 1.0
        self.dash_cd = 0.0
        self.dash_t = 0.0
        self.face = 1.0
        self.angle = 0.0
        self.bump_cd = 0.0

    def update(self, dt, keys, game):
        ax = ay = 0.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            ax -= 1.0
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            ax += 1.0
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            ay -= 1.0
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            ay += 1.0

        exhausted = self.breath <= 0.12
        accel = 1600.0 if exhausted else 2300.0
        top = 165.0 if exhausted else 262.0

        if self.dash_t > 0:
            self.dash_t -= dt
        elif ax or ay:
            n = math.hypot(ax, ay)
            ax, ay = ax / n, ay / n
            if ax:
                self.face = 1.0 if ax > 0 else -1.0
            self.vx += ax * accel * dt
            self.vy += ay * accel * dt
            damp = math.exp(-3.1 * dt)
            self.vx *= damp
            self.vy *= damp
            sp = math.hypot(self.vx, self.vy)
            if sp > top:
                k = top / sp
                self.vx *= k
                self.vy *= k
        else:
            # mouse steering: chase the cursor and settle onto it
            mx, my = game.mouse
            dx, dy = mx - self.x, my - self.y
            d = math.hypot(dx, dy)
            if d > 1.5:
                nx, ny = dx / d, dy / d
                self.face = 1.0 if nx >= 0 else -1.0
                want = min(top, d * 4.4)
                if d < 10:
                    want *= d / 10.0
                f = 1.0 - math.exp(-7.5 * dt)
                self.vx += (nx * want - self.vx) * f
                self.vy += (ny * want - self.vy) * f
            else:
                damp = math.exp(-9.0 * dt)
                self.vx *= damp
                self.vy *= damp

        self.dash_cd = max(0.0, self.dash_cd - dt)
        self.bump_cd = max(0.0, self.bump_cd - dt)

        self.x += self.vx * dt
        self.y += self.vy * dt
        speed = math.hypot(self.vx, self.vy)
        if speed > 20:
            self.angle = math.atan2(self.vy, self.vx)

        # arena walls
        pad = 14
        if self.x < pad:
            self.x = pad
            self.vx = abs(self.vx) * 0.4
        elif self.x > W - pad:
            self.x = W - pad
            self.vx = -abs(self.vx) * 0.4
        if self.y < pad:
            self.y = pad
            self.vy = abs(self.vy) * 0.4
        elif self.y > H - pad:
            self.y = H - pad
            self.vy = -abs(self.vy) * 0.4

        # rocks
        for rock in game.rocks:
            rr = rock.collide_radius() + self.r
            dx, dy = self.x - rock.x, self.y - rock.y
            d = math.hypot(dx, dy)
            if 0 < d < rr:
                push = rr - d
                self.x += dx / d * push
                self.y += dy / d * push
                self.vx *= 0.35
                self.vy *= 0.35
                rock.lit = 1.0
                if self.bump_cd <= 0 and speed > 90:
                    self.bump_cd = 0.25
                    game.audio.play("thud", 0.5)
                    for _ in range(4):
                        ang = random.uniform(0, math.tau)
                        game.particles.append(Particle(
                            self.x, self.y,
                            math.cos(ang) * random.uniform(20, 80),
                            math.sin(ang) * random.uniform(20, 80),
                            random.uniform(0.2, 0.45), 2, C_ECHO_DIM))

        # breathing
        if speed < 30:
            reg = REGEN_IDLE
        else:
            reg = REGEN_MOVE
        self.breath = clamp(self.breath + reg * dt - game.level * 0.0012 * dt, 0.0, 1.0)

        # ambient trail
        if speed > 120 and random.random() < 0.55:
            game.particles.append(Particle(
                self.x - self.vx * 0.03, self.y - self.vy * 0.03,
                -self.vx * 0.12 + random.uniform(-14, 14),
                -self.vy * 0.12 + random.uniform(-14, 14),
                random.uniform(0.25, 0.55), 2, C_PLAYER))

    def dash(self, game):
        if self.dash_cd > 0 or self.breath < DASH_COST:
            return
        dx, dy = self.vx, self.vy
        d = math.hypot(dx, dy)
        mx, my = game.mouse
        mdx, mdy = mx - self.x, my - self.y
        md = math.hypot(mdx, mdy)
        if md > 18 and (d < 8 or game.mouse_idle < 0.9):
            dx, dy, d = mdx, mdy, md
        if d < 20:
            dx, dy = self.face, 0.0
            d = 1.0
        self.vx = dx / d * DASH_SPEED
        self.vy = dy / d * DASH_SPEED
        self.dash_t = 0.22
        self.dash_cd = DASH_CD
        self.breath = clamp(self.breath - DASH_COST, 0.0, 1.0)
        game.audio.play("dash", 0.55)
        game.shake = max(game.shake, 2.0)
        for _ in range(14):
            ang = random.uniform(0, math.tau)
            game.particles.append(Particle(
                self.x, self.y,
                math.cos(ang) * random.uniform(40, 150),
                math.sin(ang) * random.uniform(40, 150),
                random.uniform(0.2, 0.5), 2, C_ECHO))

    def draw(self, surf, ox=0, oy=0, t=0.0):
        x, y = self.x + ox, self.y + oy
        glow = 0.9 if self.breath > 0.2 else 0.55
        pygame.draw.circle(surf, (5, 12, 12), (int(x), int(y)), 42)
        pygame.draw.circle(surf, (7, 20, 20), (int(x), int(y)), 27)
        pygame.draw.circle(surf, (10, 32, 30), (int(x), int(y)), 16)

        ca, sa = math.cos(self.angle), math.sin(self.angle)

        def rot(px, py):
            return (x + px * ca - py * sa, y + px * sa + py * ca)

        wig = math.sin(t * 9.0) * 6.0
        tail = [rot(-8, 0), rot(-25, -8 + wig), rot(-25, 8 + wig)]
        pygame.draw.polygon(surf, (12, 44, 44), tail)
        pygame.draw.polygon(surf, dim(C_PLAYER, 0.55 * glow), tail, 1)

        body = [rot(13, 0), rot(8, -8), rot(-3, -9), rot(-9, 0),
                rot(-3, 9), rot(8, 8)]
        pygame.draw.polygon(surf, (14, 48, 46), body)
        pygame.draw.polygon(surf, dim(C_PLAYER, 0.9 * glow), body, 2)
        pygame.draw.circle(surf, dim(C_PLAYER, 0.25 * glow), (int(rot(4, 0)[0]), int(rot(4, 0)[1])), 4)

        # antennae
        sway = math.sin(t * 4.0) * 2.0
        for s in (-1, 1):
            pygame.draw.line(surf, dim(C_PLAYER, 0.6 * glow),
                             rot(9, s * 3), rot(25, s * 8 + sway), 1)

        # dash readiness ring
        if self.dash_cd <= 0:
            pygame.draw.circle(surf, dim(C_ECHO, 0.12), (int(x), int(y)), 15, 1)


# --------------------------------------------------------------------------- #
#  Game
# --------------------------------------------------------------------------- #
class Game:
    def __init__(self, screen):
        self.screen = screen
        self.audio = Audio()
        self.font_big = PixelFont(15)
        self.font_h = PixelFont(6)
        self.font_m = PixelFont(3)
        self.font_s = PixelFont(2)
        self.font_xs = PixelFont(1)
        self.state = STATE_TITLE
        self.t = 0.0
        self.best = load_best()
        self.shake = 0.0
        self.heart_timer = 0.6
        self.vignette = self._build_vignette()
        self.scanlines = self._build_scanlines()
        self.player = Player(W / 2, H / 2)
        self.rocks = []
        self.plankton = []
        self.hunters = []
        self.pulses = []
        self.particles = []
        self.texts = []
        self.score = 0.0
        self.level = 1
        self.level_timer = 0.0
        self.death_timer = 0.0
        self.boss_timer = 0.0
        self.flash_t = 0.0
        self.flash_label = ""
        self.spawn_timer = 0.0
        self.bar_flash = 0.0
        self.killer = None
        self.running = True
        self.muted = False
        self.boss = None
        self.spikes = []
        self.hint_t = 0.0
        self.mouse = (W // 2, H // 2)
        self.mouse_idle = 0.0
        self.mouse_fire = False
        self.mouse_dash = False
        self.pulse_cd = 0.0

    # -- assets ------------------------------------------------------------
    @staticmethod
    def _build_vignette():
        small = pygame.Surface((64, 36), pygame.SRCALPHA)
        for yy in range(36):
            for xx in range(64):
                nx = (xx - 31.5) / 31.5
                ny = (yy - 17.5) / 17.5
                d = clamp(math.hypot(nx, ny) / 1.3, 0, 1)
                small.set_at((xx, yy), (0, 0, 0, int(168 * d ** 2.0)))
        return pygame.transform.smoothscale(small, (W, H))

    @staticmethod
    def _build_scanlines():
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        for y in range(0, H, 3):
            s.fill((0, 0, 0, 20), (0, y, W, 1))
        return s

    def make_icon(self):
        s = pygame.Surface((64, 64), pygame.SRCALPHA)
        pygame.draw.circle(s, (4, 9, 12), (32, 32), 31)
        pygame.draw.circle(s, (40, 120, 112), (32, 32), 26, 2)
        pygame.draw.circle(s, (80, 210, 195), (32, 32), 17, 2)
        pygame.draw.circle(s, (150, 255, 240), (32, 32), 8, 2)
        pygame.draw.circle(s, (200, 255, 248), (32, 32), 4)
        return s

    # -- run lifecycle -----------------------------------------------------
    def start_run(self):
        self.state = STATE_PLAY
        self.t = 0.0
        self.score = 0.0
        self.level = 1
        self.level_timer = 0.0
        self.death_timer = 0.0
        self.boss_timer = 0.0
        self.flash_t = 0.0
        self.bar_flash = 0.0
        self.pulse_cd = 0.0
        self.killer = None
        self.shake = 0.0
        self.heart_timer = 0.6
        self.spawn_timer = 0.0
        self.particles.clear()
        self.texts.clear()
        self.pulses.clear()
        self.boss = None
        self.spikes = []
        self._begin_level(1)

    def _begin_level(self, level):
        self.level = level
        cfg = LEVELS[level - 1]
        self.state = STATE_PLAY
        self.rocks = self._make_rocks()
        self.pulses.clear()
        self.particles.clear()
        self.texts.clear()
        self.player = Player(W / 2, H / 2)
        self.hunters = []
        self.boss = None
        self.spikes = []
        self.spawn_timer = 0.0

        quota = BOSS_PLANKTON if cfg["boss"] else cfg["quota"]
        self.plankton = []
        for _ in range(quota):
            self._spawn_plankton()

        if cfg["boss"]:
            self._make_spikes()
            bx, by = self._boss_spawn()
            self.boss = Leviathan(bx, by)
            self.audio.play("roar", 0.55)
            self.shake = max(self.shake, 3.0)

        for kind in cfg["hunters"]:
            self._spawn_hunter(kind)

        self.flash_t = 2.6
        self.flash_label = "DEPTH %d/5  %s" % (level, cfg["name"])
        self.hint_t = 7.0 if cfg["boss"] else 0.0

    def _make_spikes(self):
        angles = (-math.pi / 2, math.pi / 6, 5 * math.pi / 6)
        for ang in angles:
            placed = False
            for attempt in range(46):
                rad = 185 + attempt * 5
                x = clamp(W / 2 + math.cos(ang) * rad, 70, W - 70)
                y = clamp(H / 2 + math.sin(ang) * rad + 10, 70, H - 70)
                if not self._blocked(x, y, 18):
                    self.spikes.append(Spike(x, y))
                    placed = True
                    break
            if not placed:
                x = clamp(W / 2 + math.cos(ang) * 205, 70, W - 70)
                y = clamp(H / 2 + math.sin(ang) * 205 + 10, 70, H - 70)
                self.spikes.append(Spike(x, y))

    def _boss_spawn(self):
        for _ in range(120):
            x = random.uniform(90, W - 90)
            y = random.uniform(90, H - 90)
            if dist(x, y, W / 2, H / 2) < 340:
                continue
            if self._blocked(x, y, 50):
                continue
            return x, y
        return W / 2, 110

    def retry_level(self):
        self.state = STATE_PLAY
        self.death_timer = 0.0
        self.killer = None
        self.shake = 0.0
        self.bar_flash = 0.0
        self.hint_t = 0.0
        self._begin_level(self.level)

    def level_clear(self):
        if self.state != STATE_PLAY:
            return
        self.state = STATE_LEVEL
        self.level_timer = 2.0
        bonus = 100 * self.level
        self.score += bonus
        self.flash_t = 0.0
        self.audio.play("depth", 0.8)

    def on_boss_dead(self):
        self.score += 500
        self.boss_timer = 2.8
        self.state = STATE_BOSS_DOWN
        self.audio.play("win", 0.8)
        self.shake = max(self.shake, 6.0)
        if self.score > self.best:
            self.best = int(self.score)
            save_best(self.best)


    def _make_rocks(self):
        rocks = []
        tries = 0
        while len(rocks) < 27 and tries < 4000:
            tries += 1
            edge = random.random() < 0.62
            if edge:
                if random.random() < 0.5:
                    x = random.choice([random.uniform(10, 210), random.uniform(W - 210, W - 10)])
                    y = random.uniform(10, H - 10)
                else:
                    x = random.uniform(10, W - 10)
                    y = random.choice([random.uniform(10, 170), random.uniform(H - 170, H - 10)])
            else:
                x = random.uniform(70, W - 70)
                y = random.uniform(70, H - 70)
            r = random.uniform(22, 66)
            if dist(x, y, W / 2, H / 2) < r + 180:
                continue
            if any(dist(x, y, o.x, o.y) < r + o.r + 22 for o in rocks):
                continue
            rocks.append(Rock(x, y, r))
        return rocks

    def _blocked(self, x, y, pad=26):
        for rock in self.rocks:
            if dist(x, y, rock.x, rock.y) < rock.collide_radius() + pad:
                return True
        return False

    def _spawn_plankton(self):
        for _ in range(120):
            x = random.uniform(26, W - 26)
            y = random.uniform(26, H - 26)
            if self._blocked(x, y, 22):
                continue
            if dist(x, y, self.player.x, self.player.y) < 120:
                continue
            if any(dist(x, y, p.x, p.y) < 34 for p in self.plankton):
                continue
            self.plankton.append(Plankton(x, y))
            return True
        return False

    def _spawn_hunter(self, kind=None):
        if len(self.hunters) >= MAX_HUNTERS:
            return
        kind = kind or random.choice(("listener", "dasher"))
        for _ in range(160):
            x = random.uniform(30, W - 30)
            y = random.uniform(30, H - 30)
            if self._blocked(x, y, 30):
                continue
            if dist(x, y, self.player.x, self.player.y) < 330:
                continue
            scale = min(1.35, 1.0 + 0.06 * (self.level - 1))
            self.hunters.append(Hunter(x, y, kind, scale))
            return

    def rand_free_point(self):
        for _ in range(60):
            x = random.uniform(40, W - 40)
            y = random.uniform(40, H - 40)
            if not self._blocked(x, y, 30):
                return x, y
        return random.uniform(40, W - 40), random.uniform(40, H - 40)

    # -- input -------------------------------------------------------------
    def on_space(self):
        if self.state == STATE_TITLE:
            self.start_run()
        elif self.state == STATE_PLAY:
            self.emit_pulse()
        elif self.state == STATE_DEAD:
            self.retry_level()
        elif self.state == STATE_WIN:
            self.start_run()

    def on_click(self, button):
        if button == 1:
            if self.state == STATE_PLAY:
                self.mouse_fire = True
                self.emit_pulse()
            else:
                self.on_space()
        elif button == 3:
            self.mouse_dash = True
            if self.state == STATE_PLAY:
                self.player.dash(self)

    def toggle_mute(self):
        self.muted = not self.muted
        try:
            if self.muted:
                pygame.mixer.pause()
            else:
                pygame.mixer.unpause()
        except Exception:
            pass

    def emit_pulse(self):
        if self.state != STATE_PLAY:
            return
        if self.pulse_cd > 0:
            return
        if self.player.breath < PULSE_COST:
            self.audio.play("empty", 0.3)
            self.bar_flash = 0.45
            self.pulse_cd = 0.3
            return
        self.pulse_cd = 0.34
        self.player.breath = clamp(self.player.breath - PULSE_COST, 0, 1)
        self.pulses.append(Pulse(self.player.x, self.player.y))
        self.audio.play("ping", 0.85)
        self.shake = max(self.shake, 1.2)
        for _ in range(12):
            ang = random.uniform(0, math.tau)
            self.particles.append(Particle(
                self.player.x, self.player.y,
                math.cos(ang) * random.uniform(50, 170),
                math.sin(ang) * random.uniform(50, 170),
                random.uniform(0.2, 0.5), 2, C_ECHO))
        for h in self.hunters:
            h.hear(self.player.x, self.player.y)
        if self.boss is not None and self.boss.hp > 0:
            if self.boss.hear(self.player.x, self.player.y):
                self.audio.play("roar", 0.5)
                self.shake = max(self.shake, 2.6)

    # -- update ------------------------------------------------------------
    def update(self, dt, keys):
        self.t += dt
        self.shake = max(0.0, self.shake - dt * 9.0)
        self.flash_t = max(0.0, self.flash_t - dt)
        self.bar_flash = max(0.0, self.bar_flash - dt)
        self.hint_t = max(0.0, self.hint_t - dt)
        self.pulse_cd = max(0.0, self.pulse_cd - dt)
        self.mouse_idle += dt
        for p in self.pulses:
            p.update(dt)
        if self.state == STATE_PLAY:
            self._update_play(dt, keys)
        elif self.state == STATE_LEVEL:
            self.level_timer -= dt
            for sp in self.spikes:
                sp.update(dt)
            if self.level_timer <= 0 and self.level < len(LEVELS):
                self._begin_level(self.level + 1)
        elif self.state == STATE_BOSS_DOWN:
            self.boss_timer -= dt
            if self.boss is not None:
                self.boss.update(dt, self)
            for sp in self.spikes:
                sp.update(dt)
            if self.boss_timer <= 0:
                self.state = STATE_WIN
        elif self.state == STATE_DYING:
            self._update_dying(dt)
        elif self.state == STATE_DEAD:
            for obj in self.rocks + self.plankton + self.hunters:
                if obj.lit > 0:
                    obj.lit = max(0.0, obj.lit - dt / 10.0)
            for sp in self.spikes:
                sp.update(dt)
        self.pulses = [p for p in self.pulses if p.alive()]
        self.particles = [p for p in self.particles if p.update(dt)]
        self.texts = [t for t in self.texts if t.update(dt)]
        self._heartbeat(dt)

    def _update_play(self, dt, keys):
        self.player.update(dt, keys, self)
        if self.mouse_fire:
            self.emit_pulse()
        if self.mouse_dash:
            self.player.dash(self)
        if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]:
            self.player.dash(self)

        self.score += dt
        cfg = LEVELS[self.level - 1]

        for rock in self.rocks:
            rock.update(dt)
        for p in self.plankton:
            p.update(dt)
        for sp in self.spikes:
            sp.update(dt)
        self._reveal()

        # collect plankton
        keep = []
        for p in self.plankton:
            if dist(p.x, p.y, self.player.x, self.player.y) < p.r + self.player.r + 5:
                self.score += 10
                self.player.breath = clamp(self.player.breath + 0.06, 0, 1)
                self.audio.play("pick", 0.5)
                for _ in range(7):
                    ang = random.uniform(0, math.tau)
                    self.particles.append(Particle(
                        p.x, p.y,
                        math.cos(ang) * random.uniform(20, 90),
                        math.sin(ang) * random.uniform(20, 90),
                        random.uniform(0.25, 0.6), 2, C_PLANK))
                self.texts.append(FloatText("+10", p.x, p.y - 12, C_PLANK, 2, 0.8))
            else:
                keep.append(p)
        self.plankton = keep

        if not cfg["boss"] and not self.plankton:
            self.level_clear()
            return

        # hunters
        for h in self.hunters:
            h.update(dt, self)
            if dist(h.x, h.y, self.player.x, self.player.y) < h.r + self.player.r - 2:
                self.die(h)
                return

        # boss
        if self.boss is not None:
            self.boss.update(dt, self)
            if self.boss.state != "dead" and self.boss.hits_player(
                    self.player.x, self.player.y, self.player.r):
                self.die(self.boss)
                return

    def _reveal(self):
        for pulse in self.pulses:
            for obj in self.rocks:
                if pulse.crossed(obj.x, obj.y, obj.r * 0.5):
                    obj.lit = 1.0
            for obj in self.plankton:
                if pulse.crossed(obj.x, obj.y, 4):
                    obj.lit = 1.0
            for obj in self.hunters:
                if pulse.crossed(obj.x, obj.y, obj.r):
                    obj.lit = 1.0
            for sp in self.spikes:
                if pulse.crossed(sp.x, sp.y, sp.r * 0.7):
                    sp.lit = 1.0
            if self.boss is not None and self.boss.hp > 0:
                if pulse.crossed(self.boss.x, self.boss.y, self.boss.r):
                    self.boss.lit = 1.0

    def die(self, killer):
        if self.state != STATE_PLAY:
            return
        self.state = STATE_DYING
        self.killer = killer
        self.death_timer = 2.4
        self.shake = 7.0
        self.audio.play("death", 0.9)
        for obj in self.rocks:
            obj.lit = 1.0
        for obj in self.plankton:
            obj.lit = 1.0
        for obj in self.hunters:
            obj.lit = 1.0
        for sp in self.spikes:
            sp.lit = 1.0
        if self.boss is not None:
            self.boss.lit = 1.0
        for _ in range(30):
            ang = random.uniform(0, math.tau)
            self.particles.append(Particle(
                self.player.x, self.player.y,
                math.cos(ang) * random.uniform(60, 260),
                math.sin(ang) * random.uniform(60, 260),
                random.uniform(0.4, 1.1), 3, C_BLOOD))
        if self.score > self.best:
            self.best = int(self.score)
            save_best(self.best)

    def _update_dying(self, dt):
        self.death_timer -= dt
        for obj in self.rocks + self.plankton + self.hunters:
            if obj.lit > 0:
                obj.lit = max(0.0, obj.lit - dt / 6.0)
        for sp in self.spikes:
            sp.update(dt)
        if self.boss is not None and self.boss.lit > 0:
            self.boss.lit = max(0.0, self.boss.lit - dt / 6.0)
        if self.death_timer <= 0:
            self.state = STATE_DEAD

    def _heartbeat(self, dt):
        if self.state not in (STATE_PLAY, STATE_DYING) or not self.hunters:
            return
        nearest = min(dist(h.x, h.y, self.player.x, self.player.y) for h in self.hunters)
        if nearest > 420:
            self.heart_timer = min(self.heart_timer, 0.9)
            return
        self.heart_timer -= dt
        if self.heart_timer <= 0:
            near = clamp(1.0 - nearest / 420.0, 0.0, 1.0)
            self.heart_timer = lerp(1.05, 0.32, near)
            self.audio.play("heart", 0.25 + 0.6 * near)
            if nearest < 80:
                self.shake = max(self.shake, 1.4)

    # -- draw --------------------------------------------------------------
    def draw(self):
        surf = self.screen
        surf.fill(C_BG)
        ox = oy = 0
        if self.shake > 0.2:
            ox = int(random.uniform(-self.shake, self.shake))
            oy = int(random.uniform(-self.shake, self.shake))

        if self.state == STATE_TITLE:
            self._draw_title(surf)
        else:
            self._draw_world(surf, ox, oy)

        surf.blit(self.vignette, (0, 0))
        surf.blit(self.scanlines, (0, 0))
        self._draw_grain(surf)

        if self.state == STATE_PLAY or self.state in (STATE_DYING, STATE_LEVEL, STATE_BOSS_DOWN):
            self._draw_hud(surf)
        if self.state == STATE_DYING:
            self._draw_dying(surf)
        elif self.state == STATE_DEAD:
            self._draw_dead(surf)
        elif self.state == STATE_LEVEL:
            self._draw_level_clear(surf)
        elif self.state == STATE_BOSS_DOWN:
            self._draw_boss_down(surf)
        elif self.state == STATE_WIN:
            self._draw_win(surf)

        self._draw_reticle(surf)

    def _draw_reticle(self, surf):
        mx, my = self.mouse
        mx = int(clamp(mx, 2, W - 3))
        my = int(clamp(my, 2, H - 3))
        if self.state == STATE_PLAY and self.player.breath < PULSE_COST:
            col = dim(C_BLOOD, 0.85)
        else:
            col = dim(C_ECHO, 0.55 if self.state == STATE_PLAY else 0.35)
        pygame.draw.circle(surf, col, (mx, my), 9, 1)
        pygame.draw.circle(surf, col, (mx, my), 1)
        for dx, dy in ((-14, 0), (14, 0), (0, -14), (0, 14)):
            pygame.draw.line(surf, dim(col, 0.6), (mx + dx, my + dy),
                             (mx + dx * 4 // 9, my + dy * 4 // 9), 1)

    def _draw_world(self, surf, ox, oy):
        for p in self.plankton:
            p.draw(surf, ox, oy, self.t)
        for rock in self.rocks:
            rock.draw(surf, ox, oy)
        for sp in self.spikes:
            sp.draw(surf, ox, oy)
        if self.boss is not None:
            self.boss.draw(surf, ox, oy, self.t)
        for h in self.hunters:
            h.draw(surf, ox, oy, self.t)
        for p in self.pulses:
            p.draw(surf, ox, oy)
        if self.state not in (STATE_DYING, STATE_WIN):
            self.player.draw(surf, ox, oy, self.t)
        for p in self.particles:
            p.draw(surf, ox, oy)
        for txt in self.texts:
            txt.draw(surf, self.font_s)

        if self.state == STATE_PLAY:
            nearest = 9999.0
            if self.hunters:
                nearest = min(dist(h.x, h.y, self.player.x, self.player.y) for h in self.hunters)
            if self.boss is not None and self.boss.hp > 0:
                nearest = min(nearest, dist(self.boss.x, self.boss.y,
                                            self.player.x, self.player.y) * 0.8)
            if nearest < 300:
                a = int(clamp(1.0 - nearest / 300.0, 0, 1) * 22)
                red = pygame.Surface((W, H), pygame.SRCALPHA)
                red.fill((120, 0, 0, a))
                surf.blit(red, (0, 0))

        if self.flash_t > 0:
            a = clamp(self.flash_t / 2.6, 0, 1)
            img = self.font_h.render(self.flash_label, False, dim(C_ECHO, a))
            surf.blit(img, (W // 2 - img.get_width() // 2, 180))

        if self.hint_t > 0 and self.flash_t < 0.6 and self.state == STATE_PLAY:
            a = clamp(self.hint_t / 1.4, 0, 1) * (0.55 + 0.45 * abs(math.sin(self.t * 1.7)))
            hint = self.font_s.render("LURE IT INTO THE FANGS", False,
                                      dim((196, 180, 255), a))
            surf.blit(hint, (W // 2 - hint.get_width() // 2, 238))

    def _draw_hud(self, surf):
        s1 = self.font_s.render("SCORE %05d" % int(self.score), False, C_UI)
        surf.blit(s1, (30, 24))
        s2 = self.font_s.render("DEPTH %d/5" % self.level, False, C_ECHO)
        surf.blit(s2, (W // 2 - s2.get_width() // 2, 20))
        s3 = self.font_s.render("BEST %05d" % self.best, False, dim(C_UI, 0.55))
        surf.blit(s3, (W - 30 - s3.get_width(), 24))

        cfg = LEVELS[self.level - 1]
        if cfg["boss"] and self.boss is not None:
            label = self.font_xs.render("LEVIATHAN", False, dim(C_BLOOD, 0.85))
            surf.blit(label, (W // 2 - label.get_width() // 2, 46))
            for i in range(BOSS_HP):
                px = W // 2 + (i - (BOSS_HP - 1) / 2) * 26
                pts = [(px, 62), (px + 7, 69), (px, 76), (px - 7, 69)]
                if i < self.boss.hp:
                    pygame.draw.polygon(surf, C_BLOOD, pts)
                else:
                    pygame.draw.polygon(surf, dim(C_BLOOD, 0.35), pts, 1)
        else:
            got = cfg["quota"] - len(self.plankton)
            obj = self.font_xs.render("PLANKTON %02d/%02d" % (max(0, got), cfg["quota"]),
                                      False, dim(C_PLANK, 0.8))
            surf.blit(obj, (W // 2 - obj.get_width() // 2, 48))

        # air bar
        bx, by, bw, bh = 34, H - 52, 210, 9
        pygame.draw.rect(surf, dim(C_ECHO, 0.22), (bx - 3, by - 3, bw + 6, bh + 6), 1)
        fill = int(bw * self.player.breath)
        low = self.player.breath <= 0.30
        blink = 1.0
        if low:
            blink = 0.55 + 0.45 * abs(math.sin(self.t * 9))
        col = C_BLOOD if low else C_ECHO
        if fill > 0:
            pygame.draw.rect(surf, dim(col, blink), (bx, by, fill, bh))
        if self.bar_flash > 0:
            pygame.draw.rect(surf, dim(C_BLOOD, 0.8), (bx - 3, by - 3, bw + 6, bh + 6), 2)
        label = self.font_xs.render("AIR", False, dim(C_UI, 0.9))
        surf.blit(label, (bx, by - 14))
        mark = bx + int(bw * PULSE_COST)
        pygame.draw.line(surf, dim(C_UI, 0.45), (mark, by - 2), (mark, by + bh + 2), 1)

        hint = self.font_xs.render("LMB PULSE   RMB DASH", False, dim(C_UI, 0.5))
        surf.blit(hint, (W - 30 - hint.get_width(), H - 40))

        if low and self.state == STATE_PLAY:
            warn = self.font_s.render("AIR LOW", False, dim(C_BLOOD, blink))
            surf.blit(warn, (W // 2 - warn.get_width() // 2, H - 78))

    def _draw_title(self, surf):
        cx, cy = W // 2, H // 2
        for k in range(3):
            phase = (self.t * 0.38 + k / 3.0) % 1.0
            r = int(phase * 680)
            a = (1.0 - phase) ** 1.6
            pygame.draw.circle(surf, dim(C_ECHO, 0.30 * a), (cx, cy - 40), max(2, r), 2)
            pygame.draw.circle(surf, dim(C_ECHO, 0.12 * a), (cx, cy - 40), max(2, r - 26), 1)

        # drifting motes
        rnd = random.Random(7)
        for i in range(26):
            mx = (rnd.uniform(0, W) + self.t * rnd.uniform(4, 14)) % W
            my = rnd.uniform(0, H)
            tw = 0.35 + 0.65 * abs(math.sin(self.t * 1.3 + i))
            pygame.draw.circle(surf, dim(C_ECHO, 0.10 * tw), (int(mx), int(my)), 1)

        title = self.font_big.render(TITLE, False, C_PLAYER)
        surf.blit(title, (cx - title.get_width() // 2 + 4, 150))
        title2 = self.font_big.render(TITLE, False, dim(C_ECHO, 0.30))
        surf.blit(title2, (cx - title2.get_width() // 2 - 3, 154))

        sub = self.font_m.render("THE DARK LISTENS", False, C_ECHO)
        surf.blit(sub, (cx - sub.get_width() // 2, 286))

        tag = self.font_xs.render("FIVE DEPTHS. ONE LEVIATHAN.", False, dim(C_ECHO, 0.55))
        surf.blit(tag, (cx - tag.get_width() // 2, 334))

        press_a = 0.40 + 0.60 * abs(math.sin(self.t * 2.1))
        press = self.font_s.render("CLICK OR SPACE TO DIVE", False, dim(C_UI, press_a))
        surf.blit(press, (cx - press.get_width() // 2, 378))

        lines = [
            "MOUSE   SWIM TOWARD THE CURSOR",
            "LMB     ECHO PULSE",
            "RMB     SILENT DASH",
            "WASD SPACE SHIFT   BACKUP CONTROLS",
            "M       MUTE",
            "ESC     QUIT",
        ]
        y = 470
        for line in lines:
            img = self.font_xs.render(line, False, dim(C_UI, 0.55))
            surf.blit(img, (cx - img.get_width() // 2, y))
            y += 22

        best = self.font_s.render("BEST %05d" % self.best, False, dim(C_ECHO, 0.85))
        surf.blit(best, (cx - best.get_width() // 2, 646))

        foot = self.font_xs.render("EVERY SOUND IS A DOOR", False, dim(C_UI, 0.3))
        surf.blit(foot, (cx - foot.get_width() // 2, 690))

    def _draw_dying(self, surf):
        a = clamp(1.0 - self.death_timer / 2.4, 0, 1)
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((52, 0, 0, int(70 * a)))
        surf.blit(overlay, (0, 0))
        if self.death_timer < 1.4:
            img = self.font_h.render("IT FOUND YOU", False, dim(C_BLOOD, clamp((1.4 - self.death_timer) / 0.5, 0, 1)))
            surf.blit(img, (W // 2 - img.get_width() // 2, 300))

    def _draw_dead(self, surf):
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((2, 4, 7, 214))
        surf.blit(overlay, (0, 0))

        img = self.font_h.render("IT FOUND YOU", False, C_BLOOD)
        surf.blit(img, (W // 2 - img.get_width() // 2, 180))

        score = self.font_m.render("SCORE %05d" % int(self.score), False, C_PLAYER)
        surf.blit(score, (W // 2 - score.get_width() // 2, 300))

        dep = self.font_s.render("DEPTH %d/5 REACHED" % self.level, False, C_ECHO)
        surf.blit(dep, (W // 2 - dep.get_width() // 2, 350))

        best = self.font_s.render("BEST %05d" % self.best, False, C_UI)
        surf.blit(best, (W // 2 - best.get_width() // 2, 386))

        again_a = 0.40 + 0.60 * abs(math.sin(self.t * 2.1))
        again = self.font_s.render("CLICK   RETRY DEPTH %d" % self.level, False, dim(C_UI, again_a))
        surf.blit(again, (W // 2 - again.get_width() // 2, 480))
        restart = self.font_xs.render("SPACE RETRY   R RESTART RUN", False, dim(C_UI, 0.6))
        surf.blit(restart, (W // 2 - restart.get_width() // 2, 516))
        quit_line = self.font_xs.render("ESC   QUIT", False, dim(C_UI, 0.45))
        surf.blit(quit_line, (W // 2 - quit_line.get_width() // 2, 544))

    def _draw_level_clear(self, surf):
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((2, 4, 7, 120))
        surf.blit(overlay, (0, 0))
        cfg = LEVELS[self.level - 1]

        img = self.font_h.render("DEPTH %d CLEARED" % self.level, False, C_ECHO)
        surf.blit(img, (W // 2 - img.get_width() // 2, 260))

        name = self.font_s.render(cfg["name"], False, dim(C_UI, 0.65))
        surf.blit(name, (W // 2 - name.get_width() // 2, 360))

        bonus = self.font_s.render("+%d PTS" % (100 * self.level), False, dim(C_ECHO, 0.8))
        surf.blit(bonus, (W // 2 - bonus.get_width() // 2, 398))

        nxt = "DESCENDING..." if self.level < len(LEVELS) - 1 else "SOMETHING IS WAITING"
        a = 0.4 + 0.6 * abs(math.sin(self.t * 2.4))
        hint = self.font_xs.render(nxt, False, dim(C_ECHO, a))
        surf.blit(hint, (W // 2 - hint.get_width() // 2, 462))

    def _draw_boss_down(self, surf):
        if self.boss_timer > 1.6:
            return
        a = clamp((1.6 - self.boss_timer) / 0.7, 0, 1)
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((30, 0, 0, int(90 * a)))
        surf.blit(overlay, (0, 0))
        img = self.font_h.render("THE LEVIATHAN FALLS", False, dim(C_BLOOD, a))
        surf.blit(img, (W // 2 - img.get_width() // 2, 300))

    def _draw_win(self, surf):
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((2, 4, 7, 200))
        surf.blit(overlay, (0, 0))

        img = self.font_h.render("THE TRENCH IS SILENT", False, C_PLAYER)
        surf.blit(img, (W // 2 - img.get_width() // 2, 176))

        sub = self.font_s.render("LEVIATHAN SLAIN - DEPTH 5/5", False, C_ECHO)
        surf.blit(sub, (W // 2 - sub.get_width() // 2, 268))

        score = self.font_m.render("SCORE %05d" % int(self.score), False, C_PLAYER)
        surf.blit(score, (W // 2 - score.get_width() // 2, 330))

        best = self.font_s.render("BEST %05d" % self.best, False, C_UI)
        surf.blit(best, (W // 2 - best.get_width() // 2, 392))

        again_a = 0.40 + 0.60 * abs(math.sin(self.t * 2.1))
        again = self.font_s.render("CLICK   DIVE AGAIN", False, dim(C_UI, again_a))
        surf.blit(again, (W // 2 - again.get_width() // 2, 488))
        quit_line = self.font_xs.render("ESC   QUIT", False, dim(C_UI, 0.45))
        surf.blit(quit_line, (W // 2 - quit_line.get_width() // 2, 534))

    def _draw_grain(self, surf):
        for _ in range(46):
            x = random.randint(0, W - 1)
            y = random.randint(0, H - 1)
            c = random.randint(10, 34)
            surf.set_at((x, y), (c, c + 2, c + 3))


# --------------------------------------------------------------------------- #
#  Entry point
# --------------------------------------------------------------------------- #
def init_pygame():
    pygame.mixer.pre_init(SR, -16, 1, 512)
    pygame.init()
    if pygame.mixer.get_init() is None:
        try:
            pygame.mixer.init()
        except pygame.error:
            pass


def run():
    init_pygame()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("ECHO - the dark listens")
    game = Game(screen)
    pygame.display.set_icon(game.make_icon())
    pygame.mouse.set_visible(False)
    clock = pygame.time.Clock()
    focus_lost = getattr(pygame, "WINDOWFOCUSLOST", -1)
    running = True
    while running:
        dt = min(0.05, clock.tick(FPS) / 1000.0)
        pos = pygame.mouse.get_pos()
        if pos != game.mouse:
            game.mouse = pos
            game.mouse_idle = 0.0
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    running = False
                elif e.key == pygame.K_SPACE:
                    game.on_space()
                elif e.key == pygame.K_r and game.state == STATE_DEAD:
                    game.start_run()
                elif e.key == pygame.K_m:
                    game.toggle_mute()
            elif e.type == pygame.MOUSEMOTION:
                game.mouse = e.pos
                game.mouse_idle = 0.0
            elif e.type == pygame.MOUSEBUTTONDOWN:
                game.on_click(e.button)
            elif e.type == pygame.MOUSEBUTTONUP:
                if e.button == 1:
                    game.mouse_fire = False
                elif e.button == 3:
                    game.mouse_dash = False
            elif e.type == focus_lost:
                game.mouse_fire = False
                game.mouse_dash = False
        game.update(dt, pygame.key.get_pressed())
        game.draw()
        pygame.display.flip()
    pygame.mouse.set_visible(True)
    if int(game.score) > game.best:
        game.best = int(game.score)
        save_best(game.best)
    pygame.quit()


class _KeyState:
    def __init__(self, pressed=()):
        self.pressed = set(pressed)

    def __getitem__(self, key):
        return key in self.pressed


def _step(game, seconds, keys=None, pulse_every=0):
    frames = int(seconds * 60)
    for i in range(frames):
        if pulse_every and i % pulse_every == 0:
            game.emit_pulse()
        game.update(1 / 60.0, keys or _KeyState())
        game.draw()


def selftest(frames=1800):
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    init_pygame()
    screen = pygame.display.set_mode((W, H))
    game = Game(screen)
    game.start_run()
    states = set()
    rng = random.Random(3)

    # 0. mouse controls
    game.start_run()
    game.rocks.clear()
    start_x = game.player.x
    game.mouse = (int(start_x + 230), int(game.player.y))
    game.mouse_idle = 0.0
    _step(game, 0.8)
    assert game.player.x > start_x + 120, "mouse steering failed"
    game.player.breath = 1.0
    game.pulse_cd = 0.0
    pulses = len(game.pulses)
    game.on_click(1)
    assert len(game.pulses) == pulses + 1, "LMB pulse failed"
    game.player.vx = game.player.vy = 0.0
    game.player.dash_cd = 0.0
    game.mouse_idle = 0.0
    game.on_click(3)
    assert game.player.dash_cd > 0 and game.player.vx > 300, "RMB dash failed"
    game.mouse_fire = game.mouse_dash = False
    game.state = STATE_TITLE
    game.on_click(1)
    assert game.state == STATE_PLAY and game.level == 1, "click-to-start failed"

    # 1. plain play + guaranteed death
    game.start_run()
    states.add(game.state)
    keys = _KeyState((pygame.K_d, pygame.K_w))
    _step(game, 3.0, keys, pulse_every=120)
    states.add(game.state)
    game.hunters[0].x = game.player.x + 4
    game.hunters[0].y = game.player.y
    game.update(1 / 60.0, _KeyState())
    states.add(game.state)
    _step(game, 2.6)
    states.add(game.state)
    assert game.state == STATE_DEAD, "death did not resolve: %s" % game.state
    dead_level = game.level
    game.on_space()
    states.add(game.state)
    assert game.state == STATE_PLAY and game.level == dead_level, "retry failed"

    # 2. walk through levels 1-4
    game.start_run()
    game.hunters.clear()
    seen_levels = []
    for lvl in range(1, 5):
        assert game.level == lvl, "expected level %d, got %d" % (lvl, game.level)
        assert len(game.plankton) == LEVELS[lvl - 1]["quota"]
        game.plankton.clear()
        game.update(1 / 60.0, _KeyState())
        assert game.state == STATE_LEVEL, "level %d did not clear" % lvl
        _step(game, 2.1)
        seen_levels.append(lvl)

    # 3. boss level
    assert game.level == 5, "boss level not reached: %d" % game.level
    assert game.boss is not None, "no boss spawned"
    assert len(game.spikes) == 3, "expected 3 spikes, got %d" % len(game.spikes)
    assert game.boss.hp == BOSS_HP
    states.add(game.state)
    _step(game, 1.0, _KeyState(), pulse_every=40)
    for _ in range(BOSS_HP):
        game.boss.take_hit(game)
    assert game.state == STATE_BOSS_DOWN, "boss did not go down: %s" % game.state
    _step(game, 3.0)
    states.add(game.state)
    assert game.state == STATE_WIN, "win screen not reached: %s" % game.state
    assert game.best >= int(game.score), "best score not saved"

    # 4. restart from win
    game.on_space()
    assert game.state == STATE_PLAY and game.level == 1
    game.draw()
    pygame.quit()
    print("selftest ok: levels=%s deaths=1 boss_hp=%d score=%d best=%d states=%s"
          % (seen_levels, BOSS_HP, int(game.score), game.best, sorted(states)))
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        raise SystemExit(selftest())
    run()
