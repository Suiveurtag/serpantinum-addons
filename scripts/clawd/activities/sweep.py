"""Sweeping the floor of the screen: a sneeze, a waltz with the broom, and it shines."""
import math

from .kit import Strip, clawd, heart, note, poof, puff, spark

W, H, AX = 44, 30, 16


def kerchief(c, p, flap=0):
    """A spotted scarf tied over his head, knot behind."""
    x, y = p['left'], p['top']
    c.rect(x + 1, y - 2, 14, 1, 'b'), c.rect(x, y - 1, 16, 2, 'b'), c.rect(x, y + 1, 16, 1, 'n')
    for k in (2, 6, 10, 14): c.px(x + k, y - 1 + (k // 4) % 2, 'W')
    c.rect(x - 2, y, 2, 2, 'b'), c.px(x - 3, y - 1 + flap, 'n'), c.px(x - 4, y - 1 + flap, 'b'), c.px(x - 3, y + 2 - flap, 'n'), c.px(x - 4, y + 3 - flap, 'b')


def broom(c, hx, hy, bx, by=H - 1, up=0):
    """The broom: handle from (hx, hy) down to its head at bx on the floor."""
    by -= up
    c.line(hx, hy, bx, by - 5, 'T'), c.line(hx + 1, hy, bx + 1, by - 5, 'u')
    lean = 1 if bx > hx + 3 else -1 if bx < hx - 3 else 0
    c.rect(bx - 1, by - 5, 4, 1, 'r')
    for j in range(4):
        c.rect(bx - 2 + round(lean * j * .8), by - 4 + j + 1, 6, 1, 'q' if j < 3 else 'Q')
        for k in range(0, 6, 2): c.px(bx - 2 + round(lean * j * .8) + k + (j % 2), by - 3 + j, 'Q')


def sweeper(c, i, bx, legs='stand', eyes='open', look=(1, 1), mouth=None, up=0, flap=0, dy=0, sx=0, hx=None, hy=None, flat=0):
    p = clawd(c, AX, H, legs=legs, eyes=eyes, look=look, mouth=mouth, la='none', ra='none', body='B', dy=dy, sx=sx, flat=flat)
    kerchief(c, p, flap)
    hx = hx if hx is not None else p['left'] + 17
    hy = hy if hy is not None else p['top'] - 1
    broom(c, hx, hy, bx, up=up)
    for q in (.30, .62):                    # both hands on the handle
        x, y = hx + (bx - hx) * q, hy + (H - 6 - up - hy) * q
        a = p['left'] + 15 if x >= p['left'] + 12 else p['left']
        c.rect(min(a, x - 1), y - 1, max(3, abs(x - a) + 2), 3, 'B')
    return p


s = Strip('sweep_in', W, H, AX, 12, False, 'a kerchief on his head, a twirl of the broom, sleeves up')
for i in range(32):
    c = s.new()
    if i < 12:
        p = clawd(c, AX, H, eyes='open' if i < 4 else 'happy', la='up' if 3 <= i < 9 else 'out', ra='up' if 3 <= i < 9 else 'out', body='B', dy=[2, 3, 1][i - 9] if i >= 9 else 0)
        if i >= 5: kerchief(c, p, i % 2)
        poof(c, AX, p['top'], 16, 5, i - 3)
    elif i < 24:
        k = i - 12
        p = clawd(c, AX, H, eyes='open', look=(1, -1 if k < 6 else 0), la='out', ra=(0, 3, 4, 3), body='B')
        kerchief(c, p)
        a = k * .9                                           # it spins in his hand
        cx, cy = p['left'] + 21, p['top'] + 4
        dx, dy = math.sin(a) * 9, math.cos(a) * 9
        if k < 10:
            c.line(cx - dx, cy - dy, cx + dx, cy + dy, 'T'), c.line(cx - dx + 1, cy - dy, cx + dx + 1, cy + dy, 'u')
            c.rect(round(cx + dx) - 2, round(cy + dy) - 1, 5, 4, 'q'), c.rect(round(cx + dx) - 2, round(cy + dy) + 1, 5, 1, 'Q')
            c.rect(cx - 1, cy - 1, 3, 3, 'B')
        else: broom(c, cx, p['top'] - 2, cx), c.rect(cx - 1, cy - 1, 3, 3, 'B')
        poof(c, cx, cy, 10, 10, k)
    else:
        sweeper(c, i, 34, eyes='angry' if i > 26 else 'open', look=(0, 0) if i > 26 else (1, 1))

DUST = [(0, 0), (2, -1), (4, 0), (6, -2), (3, -3)]
def dust(c, x, n, i):
    for k, (dx, dy) in enumerate(DUST[:n]): puff(c, x + dx, H - 2 + dy - (1 if (i + k) % 4 < 2 else 0), 1 if k % 2 else 2 if n > 3 and k == 2 else 1, 'l', 'g')

s = Strip('sweep_go', W, H, AX, 10, True, 'walking along the floor, a stroke of the broom at every other step, the dust rolls ahead')
for i in range(16):
    c = s.new()
    k = i % 8
    bx = [27, 28, 30, 33, 35, 35, 32, 29][k]
    p = sweeper(c, i, bx, legs='walkA' if i % 4 < 2 else 'walkB', up=2 if k in (6, 7) else 0, flap=i // 2 % 2, sx=[0, 0, 1, 1, 2, 2, 1, 0][k], dy=1 if i % 4 == 1 else 0)
    dust(c, 36 + (k if 2 <= k < 6 else 3) // 2, 3, i)
    if 3 <= k < 7:
        for n in range(3): c.px(38 + n * 2 - k % 2, H - 5 - (k - 3) - n % 2 * 2, 'l')

s = Strip('sweep_rest', W, H, AX, 8, False, 'leaning on the broom, he wipes his forehead and breathes out')
for i in range(34):
    c = s.new()
    wipe = 6 <= i < 18
    p = clawd(c, AX, H, eyes='shut' if wipe or 20 <= i < 26 else 'open', mouth='o' if 20 <= i < 26 else 'smile' if i >= 26 else None, la='none' if wipe else 'low', ra='none', sx=2 if i > 1 else 1, body='B', look=(0, 0))
    kerchief(c, p)
    broom(c, 31, p['top'] + 1, 31)
    c.rect(p['left'] + 14, p['top'] + 2, 5, 3, 'B'), c.rect(29, p['top'] + 1, 4, 3, 'B')
    if wipe:
        x = p['left'] + 1 + [0, 2, 4, 6, 8, 6, 4, 2][(i - 6) % 8]
        c.rect(p['left'] - 2, p['top'] + 4, 4, 3, 'B'), c.line(p['left'] - 2, p['top'] + 4, x, p['top'] + 2, 'B')
        c.rect(x, p['top'] + 1, 4, 3, 's'), c.rect(x, p['top'] + 1, 4, 2, 'B')
    for k in range(2):
        t = (i + k * 5) % 10
        if 4 <= i < 18 and t < 6: c.px(p['left'] - 3 - t // 2, p['top'] + t, 'y'), c.px(p['left'] - 3 - t // 2, p['top'] + 1 + t, 'b')
    if 20 <= i < 26: puff(c, p['left'] + 19 + (i - 20), p['top'] + 8, [1, 1, 2, 1, 1, 0][i - 20], 'W', None)
    dust(c, 37, 3, 0)

s = Strip('sweep_sneeze', W, H, AX, 12, False, 'the dust tickles... a huge sneeze blows the heap away')
for i in range(46):
    c = s.new()
    if i < 18:
        k = i
        p = sweeper(c, i, 34, eyes='open' if k < 3 else 'half' if k < 8 else 'squeeze', look=(1, 0) if k < 3 else (0, 0), mouth=None if k < 5 else 'o' if k % 6 < 3 else 'O', sx=-([0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4][k]), dy=0)
        dust(c, 37, 4, i)
        for n in range(3): c.px(p['left'] + 18 - (k + n * 3) % 8, p['top'] + 6 + [0, 1, 0, -1][(k + n) % 4] + n, 'l')
    elif i < 26:
        k = i - 18
        p = sweeper(c, i, 34, eyes='squeeze', mouth='O', sx=4 if k < 5 else 2, flat=2 if k < 5 else 1, flap=1)
        for n in range(9):
            q = (n * 7) % 11
            x = p['left'] + 18 + k * 3 + q
            c.px(x, p['top'] + 5 + (n - 4) * (k + 2) / 4, 'W' if n % 2 else 'y')
        for n, (dx, dy) in enumerate(DUST): puff(c, 37 + dx + k * 3, H - 2 + dy - k * (1 + n % 3), max(0, 2 - k // 3), 'l', 'g')
    else:
        k = i - 26
        p = sweeper(c, i, 34, eyes='x' if k < 5 else 'wide' if k < 10 else 'happy', look=(0, 0) if k < 5 or k >= 10 else (1, 0), mouth='wavy' if k < 5 else 'o' if k < 10 else 'smile')
        if k >= 10:
            for n, (x, y) in enumerate(((39, 25), (36, 20), (42, 17))): spark(c, x, y, [0, 1, 2, 1][(k + n * 2) % 4] if (k + n * 2) % 8 < 4 else 0, 'q' if n % 2 else 'W')

s = Strip('sweep_dance', W, H, AX, 10, False, 'nobody is watching: he waltzes with the broom')
for i in range(48):
    c = s.new()
    t = i / 48 * 6.283 * 2
    sway = round(math.sin(t) * 3)
    hop = 1 if i % 8 in (2, 3) else 0
    p = clawd(c, AX + sway, H, legs='left' if sway < -1 else 'right' if sway > 1 else 'stand', eyes='calm' if i % 24 < 16 else 'happy', mouth='smile', la=(0, 3, 4, 3), ra=(0, 3, 5, 3), body='B', dy=hop, sx=round(math.cos(t) * 2))
    kerchief(c, p, i // 3 % 2)
    bx = 33 + sway + round(math.cos(t) * 2)
    broom(c, bx - round(math.cos(t) * 3), p['top'] - 3, bx, up=hop)
    c.rect(p['left'] + 18, p['top'] + 4, max(3, bx - p['left'] - 18), 3, 'B')
    for n in range(3):
        q = (i + n * 8) % 24
        if q < 16: note(c, [3, 22, 38][n] + [0, 1, 1, 0][q // 2 % 4], 10 - q // 2 + [0, 0, 2][n], 'hbq'[n], n % 2)
    if 20 <= i < 28: heart(c, 25, 8 - (i - 20) // 2)

s = Strip('sweep_out', W, H, AX, 10, False, 'spotless: the floor shines, a thumb up, the broom and the kerchief go')
for i in range(40):
    c = s.new()
    if i < 22:
        p = clawd(c, AX, H, eyes='happy' if i % 12 < 9 else 'wink', mouth='smile' if i < 10 else 'D', la=(0, 5, 3, 3), ra=(0, 2, 4, 3), body='B', dy=[0, 2, 3, 2][i % 4] if 2 <= i < 10 else 0)
        kerchief(c, p, i // 2 % 2)
        broom(c, p['left'] + 20, p['top'] - 3, p['left'] + 20, up=[0, 2, 3, 2][i % 4] if 2 <= i < 10 else 0)
        c.rect(p['left'] + 19, p['top'] + 2, 3, 3, 'B')
        for n, (x, y) in enumerate(((3, 27), (9, 28), (33, 27), (40, 28), (37, 22), (2, 20))):
            t = (i + n * 3) % 9
            if t < 5: spark(c, x, y, [0, 1, 2, 1, 0][t], 'q' if n % 2 else 'y')
    else:
        k = i - 22
        p = clawd(c, AX, H, eyes='happy' if k < 12 else 'open', body='B')
        if k < 2: kerchief(c, p), broom(c, p['left'] + 20, p['top'] - 3, p['left'] + 20)
        poof(c, p['left'] + 20, H - 12, 10, 20, k), poof(c, AX, p['top'], 18, 5, k)
