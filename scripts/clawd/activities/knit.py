"""Knitting: a scarf that grows row after row, a ball of wool that fights back, then he wears it."""
import math

from .kit import Strip, clawd, heart, orbit, poof

W, H, AX = 44, 24, 19
BALL = [['..RrrR..', '.rrHrrr.', 'rrrrHrrr', 'RrHrrHrr', 'rrrHrrrR', '.rrrHrr.', '..RrrR..'],
        ['..rrrr..', '.RrrrHr.', 'rrrHrrrr', 'rHrrrrHr', 'rrrrHrrr', '.rHrrrR.', '..rrrr..']]


def specs(c, p, dx=0, dy=0):
    """The round glasses."""
    x, y = p['left'] + dx, p['top'] + dy
    for ox in (0, 10):
        for a, b in ((1, 0), (2, 0), (3, 0), (4, 0), (0, 1), (5, 1), (0, 2), (5, 2), (0, 3), (5, 3), (0, 4), (5, 4), (1, 5), (2, 5), (3, 5), (4, 5)): c.px(x + ox + a, y + b, 'd')
    c.rect(x + 6, y + 2, 4, 1, 'd')


def ball(c, x, t=0, y=0):
    c.put(BALL[t % 2], x, H - 7 + y)


def thread(c, x0, y0, x1, y1, sag=3):
    n = max(abs(x1 - x0), 1)
    for i in range(n + 1):
        q = i / n
        c.px(x0 + (x1 - x0) * q, y0 + (y1 - y0) * q + math.sin(q * 3.14) * sag, 'r')


def piece(c, x, y, rows, side=-1):
    """The scarf: hangs from the needles, then runs along the floor. rows = how many rows are knitted."""
    col = lambda k: 'w' if k // 2 % 3 == 2 else 'r'
    drop = H - 2 - y
    for k in range(rows):                                   # the last row knitted is the one on the needles
        j = rows - 1 - k
        ch = col(k)
        if j < drop: c.rect(x, y + j, 6, 1, ch); c.px(x + 5, y + j, 'R' if ch == 'r' else 'l')
        else:
            a = x + side * (j - drop + 1) + (0 if side < 0 else 5)
            if a > 0: c.rect(a, H - 2, 1, 2, ch)


def knitting(c, i, rows, eyes='open', look=(0, 1), mouth=None, pull=0, ballx=34, still=False, **kw):
    t = 0 if still else i
    p = clawd(c, AX, H, legs='sit', eyes=eyes, look=look, mouth=mouth, la='none', ra='none', **kw)
    specs(c, p)
    m = t % 4
    cy = p['top'] + 7
    ball(c, ballx, (i // 4) if not still else 0)
    thread(c, p['left'] + 14, cy, ballx + 2, H - 6, sag=3 - pull)
    piece(c, AX - 3, cy + 1, rows)
    a, b = ([0, 1, 1, 0][m], [1, 0, 0, 1][m])                  # the needles cross and slide
    c.line(p['left'] - 1, cy - 4 + a, AX + 3 + a, cy + 1, 'W'), c.line(p['left'] + 16, cy - 4 + b, AX - 4 - b, cy + 1, 'l')
    c.rect(p['left'] - 1 + a, cy - 2 + a, 4, 3, '#'), c.rect(p['left'] - 1 + a, cy + 1 + a, 4, 1, 's')
    c.rect(p['left'] + 13 - b, cy - 2 + b, 4, 3, '#'), c.rect(p['left'] + 13 - b, cy + 1 + b, 4, 1, 's')
    return p


s = Strip('knit_in', W, H, AX, 12, False, 'round glasses on, he sits down, a ball of wool rolls up to him, out come the needles')
for i in range(34):
    c = s.new()
    if i < 12:
        p = clawd(c, AX, H, eyes='open' if i < 6 else 'happy', look=(0, 0), la='up' if 3 <= i < 8 else 'out', ra='up' if 3 <= i < 8 else 'out', dy=[2, 3, 1][i - 9] if i >= 9 else 0)
        if i >= 3: specs(c, p, dy=[-5, -2, 0][min(2, i - 3)])
    elif i < 24:
        k = i - 12
        p = clawd(c, AX, H, legs='sit', eyes='open' if k > 2 else 'happy', look=(1, 0) if k > 2 else (0, 0), flat=1 if k == 0 else 0, la='low', ra='low')
        specs(c, p)
        bx = round(max(34, 46 - k * 1.4)) if k < 9 else [33, 34, 34][min(2, k - 9)]
        ball(c, bx, k)
        if k < 9: thread(c, bx + 8, H - 1, W + 4, H - 1, 0)
    else: knitting(c, i, max(1, (i - 24) // 3), look=(0, 1))

ROWS = {1: 6, 2: 15, 3: 24}
for stage, rows in ROWS.items():
    s = Strip(f'knit_{stage}', W, H, AX, 8, True, ['a few rows so far', 'it reaches the floor', 'long enough to trail on the floor'][stage - 1] + ': the needles click, the ball turns')
    for i in range(24):
        c = s.new()
        knitting(c, i, rows, eyes='shut' if i in (9,) else 'calm' if i >= 16 else 'open', look=(0, 1) if i < 12 else (0, 0) if i >= 16 else (-1, 1), sx=[0, 0, 0, 1, 1, 1, 0, 0, 0, -1, -1, -1][i // 2 % 12])
    if stage < 3:                                             # the next rows go by, at speed
        nxt = ROWS[stage + 1]
        s = Strip(f'knit_fast_{stage}', W, H, AX, 14, False, 'a burst of speed: the rows pile up')
        for i in range(40):
            c = s.new()
            n = round(rows + (nxt - rows) * min(1, max(0, (i - 4) / 32)))
            p = knitting(c, i * 2 + i // 2, n, eyes='angry' if 3 <= i < 37 else 'open', look=(0, 1), mouth='tongue' if 3 <= i < 37 else None, pull=2 if i % 4 < 2 else 0)
            if 3 <= i < 37:
                for k in range(2): c.px(p['left'] + (-4 if k else 19) + (i % 3) * (-1 if k else 1), p['top'] + 3 + (i + k) % 4, 'W')

s = Strip('knit_count', W, H, AX, 8, False, 'he holds his work up, counts the stitches from one end to the other, and nods')
for i in range(30):
    c = s.new()
    if i < 2 or i >= 28: knitting(c, 0, ROWS[2], still=True)
    else:
        up = 3 if 4 <= i < 26 else 1
        counting = 6 <= i < 20
        p = clawd(c, AX, H, legs='sit', eyes='open' if i < 20 else 'happy', look=([-1, 0, 1, 1, 0, -1][(i - 6) // 2 % 6], 1) if counting else (0, 1) if i < 20 else (0, 0), mouth='line' if counting and i % 2 else 'smile' if i >= 20 else None, la='none', ra='none', dy=i % 2 if 20 <= i < 24 else 0)
        specs(c, p); ball(c, 34)
        y = p['top'] + 9 - up
        piece(c, AX - 3, y + 1, ROWS[2] + up)
        c.rect(p['left'] - 2, y, 20, 1, 'W'), c.rect(p['left'] - 3, y - 1, 3, 4, '#'), c.rect(p['left'] + 16, y - 1, 3, 4, '#')
        thread(c, p['left'] + 17, y + 1, 36, H - 6, 2)
        if counting: c.px(AX - 3 + (i - 6) // 2 % 6, y - 1, 'q'), c.px(AX - 3 + (i - 6) // 2 % 6, y - 2, 'q')

s = Strip('knit_tug', W, H, AX, 12, False, 'the wool is stuck: he tugs, tugs harder, and the ball flies up and lands on his head')
for i in range(48):
    c = s.new()
    if i < 18:
        hard = 8 <= i
        lean = 0 if i < 3 else (-2 if i % 4 < 2 else -1) if not hard else (-3 if i % 4 < 2 else -2)
        p = knitting(c, 0, ROWS[2], still=True, eyes='open' if i < 3 else 'angry' if not hard else 'squeeze', look=(1, 0) if i < 3 else (0, 0), sx=lean, pull=3 if i >= 3 else 0, ballx=34 + (i % 2 if hard else 0))
        if hard and i % 4 < 2: c.px(33, H - 9, 'W'), c.px(42, H - 8, 'W')
    else:
        k = i - 18
        q = min(1, k / 8)
        p = clawd(c, AX, H, legs='sit', eyes='wide' if k < 8 else 'x' if k < 16 else 'open' if k < 20 else 'happy', look=(1, -1) if k < 8 else (0, -1), la='low', ra='low', flat=2 if k in (8, 9) else 1 if k == 10 else 0, sx=-2 if k < 4 else 0)
        specs(c, p, dy=2 if 8 <= k < 18 else 0)
        piece(c, AX - 3, p['top'] + 8, ROWS[2])
        if k < 8: bx, by = 34 - q * 19, H - 7 - math.sin(q * 3.14) * 12 - q * 9
        elif k < 22: bx, by = 15, p['top'] - 7 + (0 if k != 9 else 1)
        else:
            u = min(1, (k - 22) / 6)
            bx, by = 15 + u * 19, (p['top'] - 7) + (H - 7 - p['top'] + 7) * u * u - math.sin(u * 3.14) * 3
        c.put(BALL[k % 2 if not 8 <= k < 22 else 0], round(bx), round(by))
        if 8 <= k < 16:
            orbit(c, AX, p['top'], k * .8, 11, n=3)


def scarf(c, p, swing=0, stage=3):
    """Round his neck, one end hanging in front."""
    y = p['top'] + 6
    for k in range(18):
        ch = 'w' if k // 2 % 3 == 2 else 'r'
        c.rect(p['left'] - 1 + k, y, 1, 3, ch)
    if stage >= 2:
        for k in range(7):
            ch = 'w' if k // 2 % 3 == 1 else 'r'
            c.rect(p['left'] + 2 + round(swing * k / 6), y + 3 + k, 4, 1, ch)
        for a in (0, 2): c.px(p['left'] + 2 + swing + a, y + 10, 'r')


s = Strip('knit_wear', W, H, AX, 10, False, 'finished: he winds the scarf round his neck, so warm, hearts; then the wool and the glasses go')
for i in range(60):
    c = s.new()
    if i < 6: knitting(c, 0, ROWS[3], still=True, eyes='happy', look=(0, 0), mouth='smile')
    elif i < 16:                                              # holding it wide open
        p = clawd(c, AX, H, eyes='shine' if i < 14 else 'happy', mouth='smile', la='up', ra='up', dy=[2, 3, 1][i - 6] if i < 9 else 0)
        specs(c, p); ball(c, 34)
        for k in range(24):
            ch = 'w' if k // 2 % 3 == 2 else 'r'
            c.rect(p['left'] - 4 + k, p['top'] + 7 + round(math.sin(k / 23 * 3.14) * 3), 1, 4, ch)
    elif i < 22:                                              # winding: a spin
        k = i - 16
        p = clawd(c, AX, H, eyes='none' if k in (2, 3) else 'happy', la='low', ra='low', dy=1 if k % 2 else 0)
        if k not in (2, 3): specs(c, p)
        ball(c, 34); scarf(c, p, stage=1)
        for a in range(8): c.px(p['left'] + (17 + a if k % 4 < 2 else -2 - a), p['top'] + 6 + a // 3, 'r' if a % 3 else 'w')
    elif i < 46:
        k = i - 22
        hop = [0, 3, 4, 3, 0, 0][k % 6] if k < 12 else 0
        p = clawd(c, AX, H, eyes='happy' if k < 12 else 'calm', mouth='D' if k < 12 else 'smile', la='up' if hop else (0, 5, 3, 3), ra='up' if hop else (0, 5, 3, 3), dy=hop, sx=0 if k < 12 else [0, 1, 1, 0, -1, -1][k // 2 % 6])
        specs(c, p); ball(c, 34); scarf(c, p, swing=[0, -1, -1, 0, 1, 1][k // 2 % 6])
        for n in range(2):
            t = k - 4 - n * 8
            if 0 <= t < 12: heart(c, [4, 32][n], 12 - t, big=t > 1)
    else:
        k = i - 46
        p = clawd(c, AX, H, eyes='happy' if k < 9 else 'open')
        if k < 2: specs(c, p)
        if k < 6: scarf(c, p)
        if k < 1: ball(c, 34)
        poof(c, 38, H - 4, 9, 7, k), poof(c, AX, p['top'] + 2, 16, 5, k - 1), poof(c, AX - 2, p['top'] + 9, 16, 5, k - 5)
