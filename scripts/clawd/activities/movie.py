"""At the cinema: popcorn and 3D glasses, the joke, the monster, the sad part."""
import math
import random

from .kit import Strip, clawd, eyes_at, poof, spark

W, H, AX = 44, 32, 20
SEAT = H - 4                                             # the cushion's top: he sits there
BX, BY = AX + 11, H - 18                                 # the popcorn stands on the right armrest


def seat(c, back=True):
    """A purple cinema armchair: its back behind him, its arms and cushion in front."""
    if back:
        c.rect(AX - 11, H - 25, 22, 22, 'P'), c.rect(AX - 10, H - 26, 20, 1, 'P')
        c.rect(AX - 9, H - 24, 18, 18, 'p')
        for x in (-6, 0, 5): c.px(AX + x, H - 21, 'P')
    else:
        c.rect(AX - 11, H - 4, 22, 4, 'P'), c.rect(AX - 10, H - 4, 20, 1, 'p')
        for x in (-16, 11): c.rect(AX + x, H - 11, 5, 11, 'P'), c.rect(AX + x, H - 12, 5, 2, 'T'), c.rect(AX + x, H - 12, 5, 1, 'u')


def glasses(c, p, i=0, eyes='open', look=(0, 0), dy=0):
    """Cardboard 3D glasses, one red lens, one blue; his eyes show through and the film glints in them."""
    x, y = p['left'], p['top'] + 1 + dy
    c.rect(x - 1, y, 18, 1, 'w')
    for ox, ch, lit in ((0, 'r', 'H'), (10, 'b', 'y')):
        c.rect(x + ox, y, 6, 5, 'w'), c.rect(x + ox + 1, y + 1, 4, 3, ch)
        if i is not None: c.px(x + ox + 1 + (i // 3) % 4, y + 1 + (i // 5) % 3, lit), c.px(x + ox + 1 + (i // 4 + 2) % 4, y + 1 + (i // 7) % 3, lit)
    c.rect(x + 6, y + 1, 4, 1, 'w')
    if dy == 0: eyes_at(c, x, p['top'], eyes, look)


def bucket(c, x, y, full=3):
    """Striped popcorn bucket, top left corner x, y; the corn heaps above."""
    for k in range(7): c.rect(x + k, y, 1, 6 if 0 < k < 6 else 4, 'w' if k % 2 else 'r')
    if full: c.put([['...W...', '.W.q.q.'], ['..Wq...', '.qWWqW.'], ['..qWq..', 'WqWWqWq']][full - 1], x, y - 2)


def helmet(c, p, up=0):
    """The empty bucket upside down on his head."""
    x, y = p['left'] + 2, p['top'] - 4 - up
    for k in range(12): c.rect(x + k, y + (0 if 1 < k < 10 else 3), 1, 8 if 1 < k < 10 else 5, 'w' if k // 2 % 2 else 'r')


def sitting(c, i, eyes='open', mouth=None, look=(0, 0), la=(0, 5, 2, 3), ra=(0, 5, 2, 3), worn=True, dy=0, flat=0, sx=0, pop=3, hand=0):
    seat(c)
    p = clawd(c, AX, SEAT, legs='none', eyes='none' if worn else eyes, look=look, mouth=mouth, la=la, ra=ra if not hand else 'none', dy=dy - 4, flat=flat, body='B', sx=sx)
    if worn: glasses(c, p, i, eyes, look)
    seat(c, False)
    if pop is not None: bucket(c, BX, BY, pop)
    if hand == 1: c.rect(AX + 8, BY + 2, 3, 3, 'B'), c.rect(BX + 1, BY - 3, 3, 3, 'B'), c.rect(AX + 9, BY - 1, 3, 4, 'B')       # in the corn
    elif hand == 2: c.rect(AX + 8, p['top'] + 4, 4, 4, 'B'), c.px(AX + 9, p['top'] + 3, 'W'), c.px(AX + 10, p['top'] + 3, 'q')
    elif hand == 3: c.rect(AX + 3, p['top'] + 6, 7, 3, 'B'), c.rect(AX + 3, p['top'] + 9, 7, 1, 's'), c.px(AX + 2, p['top'] + 6, 'W'), c.px(AX + 2, p['top'] + 7, 'q')
    return p


s = Strip('movie_in', W, H, AX, 12, False, 'a clapperboard claps, an armchair appears, he jumps in with 3D glasses and a bucket of popcorn')
for i in range(46):
    c = s.new()
    if i < 18:
        clawd(c, AX, H, eyes='happy' if i > 11 else 'open', look=(1, -1) if 2 <= i <= 11 else (0, 0), la='out', ra='up', body='B')
        if 3 <= i < 17:
            x, y = AX + 9, 3
            gap = [4, 4, 4, 3, 2, 0][i - 6] if 6 <= i < 12 else 4 if i < 6 else 0
            c.rect(x, y + 5, 12, 8, 'k'), c.rect(x, y + 5, 12, 1, 'G')
            for k in range(3): c.rect(x + 2, y + 7 + k * 2, 8 - k * 2, 1, 'l')
            for k in range(12):
                yy = y + 3 - round(gap * k / 11)
                c.rect(x + k, yy, 1, 2, 'w' if (k // 2) % 2 else 'k')
            if i in (11, 12, 13):
                for dx, dy in ((-2, 1), (-3, 4), (13, 1), (14, 4), (6, -1)): c.px(x + dx + (i - 11) * (1 if dx > 6 else -1), y + dy, 'q')
        poof(c, AX + 15, 11, 10, 8, i - 2), poof(c, AX + 15, 11, 12, 10, i - 15)
    else:
        k = i - 18
        if k < 9:
            if k >= 1: seat(c)
            hop = [0, 0, 2, 6, 9, 10, 8, 5, 2][k]
            p = clawd(c, AX, H, eyes='happy', la='up' if k > 1 else 'out', ra='up' if k > 1 else 'out', dy=hop, body='B')
            if k > 6: seat(c, False)
            poof(c, AX, H - 12, 26, 20, k)
        else:
            j = k - 9
            p = sitting(c, i, eyes='happy', worn=j >= 7, flat=1 if j < 2 else 0, la='up' if 4 <= j < 8 else (0, 5, 2, 3), ra='up' if 4 <= j < 8 else (0, 5, 2, 3), mouth='smile' if j > 7 else None, pop=3 if j >= 12 else None)
            if 4 <= j < 7: glasses(c, p, 0, dy=[-5, -3, -1][j - 4])
            poof(c, BX + 3, BY + 2, 8, 6, j - 11)

s = Strip('movie_watch', W, H, AX, 8, True, 'glued to the film: a handful of popcorn now and then, the picture flickers in his lenses')
for i in range(32):
    c = s.new()
    k = i % 16
    hand = [0, 0, 0, 1, 1, 2, 3, 3, 0, 0, 0, 0, 0, 0, 0, 0][k]
    chew = 8 <= k < 15
    sitting(c, i, eyes='shut' if i in (1, 27) else 'wide' if 18 <= i < 24 else 'open', mouth=('chewA' if k % 2 else 'chewB') if chew else 'o' if hand >= 2 else None, hand=hand, look=(0, 0))

s = Strip('movie_laugh', W, H, AX, 12, False, 'a joke: he roars with laughter, slaps the armrest, tears in his eyes')
for i in range(36):
    c = s.new()
    ha = 3 <= i < 31
    b = [0, 1, 2, 1][i % 4] if ha else 0
    p = sitting(c, i, eyes='happy' if i >= 3 else 'open', mouth='D' if ha else 'smile' if i > 30 else None, dy=b, la=(0, 1 if i % 4 < 2 else 6, 3, 4) if ha else (0, 5, 2, 3))
    if ha:
        for k in range(3):                               # the armrest shakes: corn hops out
            t = (i + k * 3) % 9
            c.px(BX + 2 + k * 2 + (t // 2) * (k - 1), BY - 3 - [0, 2, 4, 5, 5, 4, 2, 0, -1][t], 'W' if k % 2 else 'q')
        for side in (-1, 1):
            t = (i + (side > 0) * 4) % 8
            if t < 6: c.px(p['left'] + (-2 - t // 2 if side < 0 else 17 + t // 2), p['top'] + 1 + t, 'y')

dice = random.Random(3)
CORN = [(dice.uniform(-2.1, 1.3), dice.uniform(-2.6, -.9), 'W' if n % 2 else 'q') for n in range(16)]
s = Strip('movie_scare', W, H, AX, 12, False, 'the monster! The popcorn flies and the bucket lands on his head; he trembles, peeks out, and dares look again')
for i in range(62):
    c = s.new()
    if i < 4: sitting(c, i, eyes='wide')
    elif i < 12:
        k = i - 4
        p = sitting(c, i, eyes='wide', mouth='O', dy=[2, 5, 6, 6, 4, 2, 0, 0][k], la='up', ra='up', pop=None)
        for side in (-1, 1):
            for n in range(3): c.px(p['left'] + (-4 - k // 2 if side < 0 else 19 + k // 2), p['top'] + n * 2 - 3, 'W')
        if k < 7:
            q = k / 7                                    # the bucket turns over in the air
            x, y = BX - q * 14, BY - math.sin(q * 3.14) * 16 - q * 3
            if k < 3: bucket(c, round(x), round(max(0, y)), 0)
            else:
                for n in range(8): c.rect(round(x) + n, round(max(0, y)), 1, 6, 'w' if n % 2 else 'r')
    elif i < 52:
        k = i - 12
        peek = 22 <= k < 34
        tremble = (k % 2) if k < 22 else 0
        seat(c)
        p = clawd(c, AX + tremble, SEAT, legs='none', eyes='none', la='up' if peek or k > 34 else (0, 4, 2, 4), ra='up' if peek or k > 34 else (0, 4, 2, 4), dy=-4, flat=2 if k < 2 else 1 if k < 22 else 0, body='B', mouth='wavy' if k < 22 else 'o')
        glasses(c, p, None if k < 22 else i, 'wide', (0, 0))
        seat(c, False)
        helmet(c, p, up=0 if k < 22 else min(3, (k - 20) // 2) if peek else min(8, 3 + (k - 34) * 2))
        if k < 22:
            for n in range(2): c.px(p['left'] + (-4 if n else 19), p['top'] - 2 + (k + n * 3) % 7, 'y')
    else:
        k = i - 52
        sitting(c, i, eyes='open' if k < 4 else 'happy', mouth='o' if k < 4 else 'smile', pop=0 if k < 2 else 3)
        poof(c, BX + 3, BY + 2, 8, 6, k)
    if i >= 5:
        t = i - 5
        for vx, vy, ch in CORN:
            x0, y0, g = BX + 3, BY - 2, .24
            land = (-vy + math.sqrt(vy * vy + 2 * g * (H - 1 - y0))) / g
            x, y = x0 + vx * t, y0 + vy * t + g / 2 * t * t
            if y < H - 1: c.px(x, y, ch)
            elif i < 56: c.px(max(1, min(W - 2, x0 + vx * land)), H - 1, ch)

s = Strip('movie_cry', W, H, AX, 8, False, 'the sad part: his lip quivers, rivers of tears, a big honk in a handkerchief')
for i in range(42):
    c = s.new()
    wail = 6 <= i < 24
    blow = 28 <= i < 36
    honk = blow and i % 4 < 2
    p = sitting(c, i if i < 4 else None, eyes='open' if i < 2 else 'sad' if i < 6 or 24 <= i < 28 or i in (36, 37) else 'squeeze' if wail or blow else 'open', look=(0, 1) if wail or blow else (0, 0), mouth='frown' if i < 6 else 'wavy' if wail else 'smile' if i >= 38 else None, dy=i % 2 if wail and i > 10 else 0, flat=1 if honk else 0, la=(0, 4, 2, 4), ra=(0, 4, 2, 4))
    if 6 <= i < 28:
        for side in (2, 12):                             # two streams down from under the lenses
            for n in range(5):
                if (i + n) % 5 != 0: c.px(p['left'] + side, p['top'] + 6 + n, 'y'), c.px(p['left'] + side + 1, p['top'] + 6 + n, 'y' if (i + n) % 3 else 'W')
        for side in (-1, 1):
            t = (i * 2 + (side > 0) * 3) % 8
            c.px(p['left'] + (0 - t if side < 0 else 15 + t), p['top'] + 3 + abs(t - 3), 'y')
    if 26 <= i < 38:
        x, y = p['left'] + 4, p['top'] + 5
        c.put(['.WWWWWW.', 'WWlWWlWW', 'WWWWWWWW', '.WlWWlW.', '..WW.W..'] if not honk else ['WWWWWWWW', 'WWlWWlWW', 'WWWWWWWW', 'WWlWWlWW', '.WW.WWW.', '..W..W..'], x, y)
        c.rect(x - 2, y + 1, 3, 3, 'B'), c.rect(x + 7, y + 1, 3, 3, 'B'), c.rect(x - 2, y + 4, 3, 1, 's'), c.rect(x + 7, y + 4, 3, 1, 's')
        if honk:
            for side in (-1, 1): c.px(AX + side * 11, p['top'] + 5, 'W'), c.px(AX + side * 12, p['top'] + 4, 'W'), c.px(AX + side * 12, p['top'] + 7, 'W')

s = Strip('movie_end', W, H, AX, 10, False, 'the end: he claps, hops down, the glasses come off, the armchair is gone')
for i in range(50):
    c = s.new()
    if i < 22:
        clap = i % 4 < 2
        p = sitting(c, i, eyes='happy', mouth='D', la='none' if i > 1 else (0, 5, 2, 3), ra='none' if i > 1 else (0, 5, 2, 3), dy=1 if clap and i > 1 else 0)
        if i > 1:
            for side in (-1, 1):
                x = AX + (-3 if side < 0 else 0) + (0 if clap else side * 5)
                c.rect(x, p['top'] + 8, 3, 3, 'B'), c.rect(x, p['top'] + 11, 3, 1, 's'), c.rect(x + (2 if side > 0 else 0) if not clap else AX - 1, p['top'] + 8, 1, 3, 's')
            if clap:
                for dx, dy in ((-6, -1), (5, -1), (-7, 2), (6, 2)): c.px(AX + dx, p['top'] + 8 + dy, 'q')
        if i > 6:
            for n in range(2): spark(c, [3, 38][n], [6, 5][n], [0, 1, 2, 1][(i + n * 2) % 4], 'q')
    else:
        k = i - 22
        hop = [2, 6, 8, 8, 6, 3, 0][k] if k < 7 else 0
        if k < 8: seat(c)
        worn = k < 11
        p = clawd(c, AX, H, eyes='none' if worn else 'happy' if k < 22 else 'open', mouth='smile' if 8 < k < 20 else None, la='up' if k < 6 or 9 <= k < 13 else 'out', ra='up' if k < 6 or 9 <= k < 13 else 'out', dy=hop, flat=1 if k == 7 else 0, body='B')
        if worn: glasses(c, p, 0, 'happy')
        elif k < 13: glasses(c, p, 0, dy=-4)
        if k < 2: seat(c, False), bucket(c, BX, BY)
        poof(c, AX, H - 12, 28, 22, k - 6), poof(c, AX, p['top'] - 1, 16, 5, k - 12)
