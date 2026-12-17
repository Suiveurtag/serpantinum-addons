"""Yoga: breathing, the tree pose, and floating, until he notices."""
import math

from .kit import Strip, clawd, orbit, poof, puff

W, H, AX = 38, 40, 19


def mat(c, n=30, y=H - 2, curl=0):
    """The yoga mat, n cells unrolled from the left; curl = the roll still at its end."""
    x0 = AX - 15
    c.rect(x0, y, n, 2, 'a'), c.rect(x0, y + 1, n, 1, 'A')
    for k in range(2, n - 1, 5): c.px(x0 + k, y, 'A')
    if curl:
        c.put({1: ['.aa.', 'aAAa', 'aAaa', '.aa.'], 2: ['.aaa.', 'aAAAa', 'aAaAa', 'aAaaa', '.aaa.']}[curl], x0 + n - 1, y + 2 - (4 if curl == 1 else 5))


def lotus(c, up=0, eyes='calm', mouth=None, hands=True, sx=0, look=(0, 0), flat=0, la='low', ra='low'):
    p = clawd(c, AX, H - 1, legs='sit', eyes=eyes, look=look, mouth=mouth, dy=up, la='none' if hands else la, ra='none' if hands else ra, sx=sx, flat=flat)
    if hands:                                            # arms down, palms up on his knees
        for side in (-1, 1):
            x = p['left'] - 3 if side < 0 else p['left'] + 16
            c.rect(x, p['top'] + 5, 3, 5, '#'), c.rect(x - (1 if side < 0 else 0), p['top'] + 9, 4, 2, '#'), c.px(x + (0 if side < 0 else 2), p['top'] + 8, 's')
    return p


def aura(c, p, r, ch='q', n=14, turn=0.0):
    for k in range(n):
        a = k / n * 6.283 + turn
        y = p['top'] + 6 + math.sin(a) * r * .86
        if y < H - 3: c.px(AX - .5 + math.cos(a) * r, y, ch)


s = Strip('zen_in', W, H, AX, 12, False, 'he unrolls a mat under his feet, bows, and sits down cross-legged')
for i in range(40):
    c = s.new()
    if i < 16:
        n = 0 if i < 3 else min(30, (i - 2) * 3)
        if n: mat(c, n, curl=0 if n >= 30 else 2 if n < 14 else 1)
        hop = [0, 2, 4, 4, 2, 0][i - 5] if 5 <= i < 11 else 0
        clawd(c, AX, H - (2 if i >= 11 else 0), eyes='open' if i < 12 else 'happy', look=(-1 + i // 5, 1) if 3 <= i < 12 else (0, 0), dy=hop, la='out' if i > 2 else (0, 6, 3, 4))
    elif i < 28:
        k = i - 16
        bow = [0, 1, 2, 3, 3, 3, 3, 2, 1, 0, 0, 0][k]
        mat(c)
        p = clawd(c, AX, H - 2, eyes='shut' if bow else 'open', flat=bow, la='none', ra='none')
        c.rect(AX - 3, p['top'] + 7, 6, 3, 's'), c.rect(AX - 2, p['top'] + 6, 4, 4, '#'), c.rect(AX, p['top'] + 6, 1, 4, 's')
    else:
        mat(c)
        k = i - 28
        lotus(c, up=[4, 2, 0][min(2, k)] if k < 3 else 0, eyes='open' if k < 6 else 'calm', flat=1 if k == 3 else 0, hands=k > 2)

s = Strip('zen_breathe', W, H, AX, 6, True, 'breathing in, breathing out: a ring of light swells and shrinks around him')
for i in range(36):
    c = s.new()
    mat(c)
    q = .5 - .5 * math.cos(i / 36 * 6.283)
    p = lotus(c, flat=1 if q < .3 else 0, mouth='o' if 20 <= i < 32 else None)
    aura(c, p, 13 + q * 4.4, 'F' if q < .5 else 'q', n=12, turn=i / 36 * 6.283 / 12 * 2)
    if 20 <= i < 34:                                     # breathing out
        t = i - 20
        for k in range(3): c.px(AX + (k - 1) * (1 + t // 3), p['top'] + 8 + t // 2 - abs(k - 1), 'W')

s = Strip('zen_tree', W, H, AX, 10, False, 'the tree pose: on one leg, arms joined overhead; he wobbles, windmills, and holds it')
for i in range(54):
    c = s.new()
    mat(c)
    if i < 6 or i >= 48:
        k = i if i < 6 else 53 - i
        if k < 3: lotus(c, up=[0, 1, 3][k], eyes='open')
        else: clawd(c, AX, H - 2, eyes='open')
        continue
    k = i - 6
    wob = 14 <= k < 28
    lean = [0, 1, 2, 3, 2, 0, -2, -3, -2, 0, 2, 1, 0, -1][k - 14] if wob else 0
    p = clawd(c, AX, H - 2, legs='none', eyes='calm' if not wob else 'wide', mouth='wavy' if wob else 'smile' if k >= 30 else None, sx=lean, la='none' if not wob else ('up' if i % 2 else 'low'), ra='none' if not wob else ('low' if i % 2 else 'up'))
    foot = p['top'] + 12
    c.rect(AX - 1, foot, 2, 4, '#')                      # the one leg
    c.rect(AX + 1, foot + 1, 3, 2, '#'), c.rect(AX + 3, foot, 2, 2, '#')     # the other foot against it
    if not wob:
        for side in (-1, 1):
            x = p['left'] - 1 if side < 0 else p['left'] + 15
            c.rect(x, p['top'] - 1, 2, 6, '#')
            c.line(x, p['top'] - 1, AX - 1 + (side > 0), p['top'] - 6, '#'), c.line(x + 1, p['top'] - 1, AX - 1 + (side > 0), p['top'] - 5, '#'), c.line(x, p['top'] - 2, AX - 1 + (side > 0), p['top'] - 7, '#')
        c.rect(AX - 1, p['top'] - 9, 2, 4, '#')
        if k >= 30:
            for n, (x, y) in enumerate(((4, 12), (33, 9), (8, 5), (30, 18))):
                t = (k + n * 4) % 14
                if t < 6: c.put(['eE', 'Ee'] if t < 3 else ['Ee', 'e.'], x + t // 2, y + t)      # leaves
    else:
        for side in (-1, 1): c.px(p['left'] + (-4 if side < 0 else 19), p['top'] + 1 + i % 3, 'y')

s = Strip('zen_rise', W, H, AX, 10, False, 'so calm that he leaves the ground')
for i in range(24):
    c = s.new()
    mat(c)
    up = round(13 * (i / 23) ** 1.6)
    p = lotus(c, up=up)
    aura(c, p, 15, 'q' if i % 4 < 2 else 'F', n=12, turn=i * .08)
    if up > 2: c.rect(AX - 6 + up // 4, H - 3, 12 - up // 4 * 2, 1, 'A')      # his shadow on the mat
    if i < 8:
        for side in (-1, 1): puff(c, AX + side * (12 + i), H - 3, [2, 2, 1, 1, 1, 0, 0, 0][i])

s = Strip('zen_float', W, H, AX, 8, True, 'floating above the mat, pebbles circling around him')
for i in range(32):
    c = s.new()
    mat(c)
    up = 13 + round(math.sin(i / 32 * 6.283 * 2) * 1.4)
    a0 = i / 32 * 6.283
    stones = [(AX + math.cos(a0 + k * 2.094) * 16, H - up - 8 + math.sin(a0 + k * 2.094) * 4, math.sin(a0 + k * 2.094) < 0, k) for k in range(3)]
    def stone(x, y, k): c.put([['.ll', 'lgG'], ['ll.', 'ggG'], ['.l.', 'lgG']][k], round(x) - 1, round(y))
    for x, y, behind, k in stones:
        if behind: stone(x, y, k)
    p = lotus(c, up=up)
    for x, y, behind, k in stones:
        if not behind: stone(x, y, k)
    c.rect(AX - 3, H - 3, 6, 1, 'A')
    for n in range(4):
        t = (i + n * 8) % 32
        if t < 10: c.px([6, 12, 25, 31][n], H - 5 - t * 1.4, 'q' if t % 4 < 2 else 'W')

s = Strip('zen_fall', W, H, AX, 12, False, 'he opens an eye, looks down... and falls flat on the mat; he laughs it off')
for i in range(60):
    c = s.new()
    mat(c)
    if i < 22:
        up = 13
        eyes, look = ('calm', (0, 0)) if i < 4 else ('wink', (0, 0)) if i < 9 else ('open', (0, 0)) if i < 12 else ('wide', (0, 1))
        flap = i >= 15
        p = lotus(c, up=up + (i % 2 if flap else 0), eyes=eyes, look=look, mouth=None if i < 9 else 'line' if i < 15 else 'O', hands=not flap, la='up' if i % 4 < 2 else 'low', ra='up' if i % 4 < 2 else 'low')
        c.rect(AX - 3, H - 3, 6, 1, 'A')
        if 11 <= i < 15: c.rect(p['left'] + 19, p['top'] - 2, 2, 4, 'r'), c.rect(p['left'] + 19, p['top'] + 3, 2, 2, 'r')
        if flap:
            for side in (-1, 1): c.px(p['left'] + (-5 if side < 0 else 20), p['top'] + i % 4, 'W'), c.px(p['left'] + (-6 if side < 0 else 21), p['top'] + 2 + i % 4, 'W')
    elif i < 26:
        up = [11, 7, 3, 0][i - 22]
        lotus(c, up=up, eyes='wide', mouth='O', hands=False, la='high', ra='high')
        for x in (-8, 0, 8): c.line(AX + x, H - up - 20, AX + x, H - up - 17, 'W')
    elif i < 42:
        k = i - 26
        p = lotus(c, flat=[4, 4, 3, 2][k] if k < 4 else 1, eyes='x' if k < 11 else 'open', mouth='wavy' if k < 11 else None, hands=False, la='low', ra='low')
        if k < 6:
            for side in (-1, 1): puff(c, AX + side * (12 + k * 1.2), H - 4 - k // 2, [3, 3, 3, 2, 1, 0][k])
        if 2 <= k < 12:
            orbit(c, AX, p['top'] - 3, k * .8, 10, n=3, size=k % 3 == 0)
    else:
        k = i - 42
        p = lotus(c, up=0, eyes='happy', mouth='D' if k < 14 else 'smile', hands=k > 14, la=(0, 1 if k % 4 < 2 else 0, 3, 4), ra='low', flat=k % 2 if k < 12 else 0)

s = Strip('zen_out', W, H, AX, 10, False, 'he stands up, stretches, rolls the mat up, and off it goes')
for i in range(34):
    c = s.new()
    if i < 4: mat(c); lotus(c, up=[0, 0, 2, 4][i], eyes='open')
    elif i < 15:
        k = i - 4
        mat(c)
        clawd(c, AX, H - 2, eyes='happy', la='high', ra='high', sx=[0, 1, 2, 2, 1, 0, -1, -2, -2, -1, 0][k], mouth='o')
    else:
        k = i - 15
        n = max(0, 30 - k * 4)
        hop = [0, 0, 0, 2, 4, 4, 2, 0][k] if k < 8 else 0
        if n > 2: mat(c, n, curl=1 if n > 16 else 2)
        elif k < 12: c.put(['.aaa.', 'aAAAa', 'aAaAa', 'aAaaa', '.aaa.'], AX - 16, H - 5)
        clawd(c, AX, H - (2 if n > 18 else 0), eyes='open' if k < 13 else 'happy' if k < 17 else 'open', look=(-1, 1) if 3 < k < 12 else (0, 0), dy=hop)
        poof(c, AX - 13, H - 4, 8, 6, k - 10)
