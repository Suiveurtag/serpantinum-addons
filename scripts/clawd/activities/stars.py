"""Star-gazing through a telescope: a planet, a shooting star, a constellation of his own."""
import math

from .kit import Strip, clawd, heart, poof, spark

W, H, AX = 50, 42, 14
PX, PY = 29, H - 17                                      # the tripod's head

SKY = [(6, 5), (15, 2), (22, 9), (31, 3), (41, 7), (46, 14), (3, 14), (37, 12)]
def sky(c, i, n=8, skip=()):
    """Stars coming and going above him."""
    for k, (x, y) in enumerate(SKY[:n]):
        if k in skip: continue
        t = (i + k * 5) % 24
        if t < 14: c.px(x, y, 'W' if t % 14 in (5, 6, 7, 8) else 'l' if k % 2 else 'q')
        if t in (6, 7) and k % 3 == 0: spark(c, x, y, 1, 'q' if k % 2 else 'y')


def scope(c, angle=.62, y=0):
    """The telescope on its tripod, its eyepiece towards him; angle in radians above the floor."""
    for dx in (-5, 0, 5): c.line(PX, PY + y, PX + dx, H - 1 + y, 'T')
    c.line(PX - 3, H - 7 + y, PX + 3, H - 7 + y, 't')
    ux, uy = math.cos(angle), -math.sin(angle)
    for k in range(-9, 15):
        r = 1 if k < -4 else 1.6 if k < 6 else 2.4
        ch = 'G' if k < -6 else 'q' if k in (-5, 5) else 'n' if k < 13 else 'y' if k == 14 else 'q'
        for o in range(-6, 7):
            v = o / 2
            if abs(v) <= r: c.px(PX + ux * k - uy * v, PY - 2 + y + uy * k + ux * v, 'b' if ch == 'n' and v < -r + 1 else ch)
    c.rect(PX - 1, PY - 1 + y, 3, 3, 'G')


s = Strip('stars_in', W, H, AX, 12, False, 'night time: he looks up, a telescope unfolds, he sets it straight and puts his eye to it')
for i in range(40):
    c = s.new()
    sky(c, i, n=min(8, i // 3))
    if i < 14:
        p = clawd(c, AX, H, eyes='open' if i < 8 else 'shine', look=(1, -1) if i > 2 else (0, 0), dy=[2, 3, 1][i - 10] if 10 <= i < 13 else 0, la='up' if 10 <= i < 13 else 'out', ra='up' if 10 <= i < 13 else 'out')
    else:
        k = i - 14
        angle = [.1, .1, .1, .1, .2, .35, .5, .7, .8, .7, .62][min(10, k)]
        step = min(3, max(0, k - 12))
        p = clawd(c, AX + step, H, eyes='open' if k < 18 else 'shut', look=(1, 0) if k < 18 else (0, 0), legs='walkA' if 12 <= k < 16 and k % 2 else 'stand', ra=(0, 5, 4, 3), sx=1 if k > 16 else 0)
        if k >= 1: scope(c, angle)
        poof(c, PX, H - 12, 18, 20, k)

s = Strip('stars_look', W, H, AX, 6, True, 'one eye on the eyepiece, the stars twinkle')
for i in range(24):
    c = s.new()
    sky(c, i)
    drift = [0, 0, .04, .08, .08, .04, 0, 0, -.04, -.08, -.08, -.04][i // 2 % 12]
    clawd(c, AX + 3, H, eyes='wink' if i not in (11, 12) else 'shut', ra=(0, 5 if i % 12 < 8 else 4, 4, 3), sx=1, la='low')
    scope(c, .62 + drift)

s = Strip('stars_shoot', W, H, AX, 12, False, 'a shooting star! He jumps, then shuts his eyes and makes a wish')
for i in range(56):
    c = s.new()
    sky(c, i)
    if 4 <= i < 18:
        t = i - 4
        x, y = 48 - t * 3.6, 1 + t * 1.1
        for n in range(9): c.px(x + n * 1.0, y - n * .33, 'W' if n < 2 else 'F' if n < 5 else 'Q')
        if t < 12: spark(c, round(x), round(y), 1, 'W')
    if i < 6: p = clawd(c, AX + 3, H, eyes='wink', sx=1, la='low', ra=(0, 5, 4, 3))
    elif i < 22:
        k = i - 6
        hop = [0, 3, 5, 6, 5, 3, 0, 0, 3, 5, 5, 3, 0, 0, 0, 0][k]
        p = clawd(c, AX + 1, H, eyes='star', look=(0, 0), mouth='D', la='high' if hop else 'out', ra=(0, 3, 3, 4) if hop else 'out', dy=hop)
    elif i < 48:
        k = i - 22
        p = clawd(c, AX, H, eyes='calm', mouth='smile' if k > 16 else None, la='none', ra='none', dy=0)
        c.rect(AX - 3, p['top'] + 7, 6, 4, 's'), c.rect(AX - 2, p['top'] + 6, 4, 5, '#'), c.rect(AX, p['top'] + 6, 1, 5, 's')      # hands together
        for n in range(3):
            t = k - 4 - n * 5
            if 0 <= t < 14:
                if n == 1: heart(c, AX - 2, p['top'] - 6 - t // 2, big=t > 2)
                else: spark(c, AX + (-9 if n else 9), p['top'] - 2 - t // 2, [0, 1, 1, 2, 2, 1, 1, 0][min(7, t // 2)], 'q')
    else: p = clawd(c, AX + (i - 48) // 3, H, eyes='happy' if i < 53 else 'open', legs='walkA' if i % 2 and i > 50 else 'stand')
    scope(c)

# the stars of the little crab, in the order they are joined
CRAB = [(2, 4), (5, 10), (9, 8), (21, 8), (25, 10), (28, 4), (21, 17), (9, 17)]
EDGES = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (3, 6), (6, 7), (7, 2)]
s = Strip('stars_draw', W, H, AX, 10, False, 'he points at the stars one after the other, and lines join them into a little crab')
for i in range(64):
    c = s.new()
    n = min(len(EDGES), max(0, (i - 6) // 4))
    done = n == len(EDGES)
    for k, (x, y) in enumerate(CRAB):
        if i > k // 2 and i < 60: spark(c, x, y, 1 if (i + k * 3) % 10 < 3 or (done and i % 6 < 3) else 0, 'q', 'W')
    for k, (a, b) in enumerate(EDGES[:n] if i < 60 else []):
        (x0, y0), (x1, y1) = CRAB[a], CRAB[b]
        steps = max(abs(x1 - x0), abs(y1 - y0))
        for t in range(1, steps):
            if t % 2 or done: c.px(x0 + (x1 - x0) * t / steps, y0 + (y1 - y0) * t / steps, 'y' if not done else 'q' if i % 6 < 3 else 'F')
    if done and i < 60:                                      # his eyes and his four legs, last
        for x in (12, 17): c.rect(x, 10, 2, 2, 'W')
        for x in (10, 13, 17, 20): c.rect(x, 18, 1, 2, 'q' if i % 6 < 3 else 'F')
    if i < 6: p = clawd(c, AX + 3 - i // 2, H, eyes='open', look=(1, -1), legs='walkA' if i % 2 else 'stand')
    elif i < 40:
        k = (i - 6) % 4
        p = clawd(c, AX, H, eyes='open', look=(1 if n > 2 else 0, -1), la='low', ra=(0, -3 - (k < 2), 3, 8), mouth='o' if k < 2 else None, sx=1 if n > 3 else 0)
        c.rect(p['left'] + 18, p['top'] - 6 - (k < 2), 2, 3, '#')
    else:
        k = i - 40
        hop = [0, 3, 4, 3, 0, 0][k % 6] if k < 18 else 0
        back = max(0, k - 18) // 2                           # then back to the eyepiece
        clawd(c, AX + min(3, back), H, eyes='star' if k < 18 else 'open', mouth='D' if k < 18 else None, legs='walkA' if k > 18 and k % 2 else 'stand', la='up' if hop else 'out', ra='up' if hop else 'out', dy=hop)
    scope(c)

PLANET = ['...qqq....', '..qFFqq...', '.qFqqqQq.u', '.qqqqqQuu.', '.qQqquuQ..', 'uuuuuqQ...', 'u.qQQQ....', '...qq.....']
s = Strip('stars_planet', W, H, AX, 8, False, 'what he sees in the lens, in a bubble: a ringed planet turning; wow')
for i in range(36):
    c = s.new()
    k = min(4, i // 2) if i < 28 else max(0, 4 - (i - 28))
    cx, cy = 24, 11
    sky(c, i, skip=(1, 2, 3))
    r = [0, 3, 6, 9, 10][k]
    if r:
        for y in range(-r, r + 1):
            for x in range(-r - 2, r + 3):
                d = (x / (r + 2)) ** 2 + (y / r) ** 2
                if d <= 1: c.px(cx + x, cy + y, 'N' if d < .78 else 'l')
        if r >= 9:
            c.put(PLANET, cx - 5, cy - 4)
            c.px(cx - 8, cy - 4, 'W'), c.px(cx + 7, cy + 4, 'W'), c.px(cx - 6, cy + 5, 'y'), c.px(cx + 5, cy - 6, 'q')
            t = (i // 2) % 8
            c.px(cx - 5 + t + 1, cy + 4 - t // 2 - (t > 5), 'W')
        c.rect(21, 23, 2, 2, 'l'), c.px(23, 26, 'l')
    p = clawd(c, AX + 3, H, eyes='wink' if i % 18 < 14 else 'wide', mouth='O' if 10 <= i < 22 else 'smile' if i >= 22 else 'o' if i > 4 else None, sx=1, la='out' if i % 18 >= 14 else 'low', ra=(0, 5, 4, 3))
    scope(c)

s = Strip('stars_out', W, H, AX, 10, False, 'a huge yawn, the telescope folds away, the stars go out one by one')
for i in range(38):
    c = s.new()
    sky(c, i, n=max(0, 8 - i // 4))
    if i < 18: p = clawd(c, AX + max(0, 3 - i), H, eyes='open' if i < 4 else 'shut', mouth=None if i < 4 else 'O' if i < 13 else 'o', la='low' if i < 4 else 'high' if i < 13 else 'out', ra='out' if i < 4 else (0, 5, 3, 4), flat=0, dy=0)
    else: p = clawd(c, AX, H, eyes='happy' if i < 32 else 'open')
    if i < 21: scope(c, .62 if i < 18 else .3)
    poof(c, PX, H - 12, 18, 22, i - 19)
