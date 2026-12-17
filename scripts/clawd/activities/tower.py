"""A tower of cubes, one by one: it sways, falls, and with patience gets its gold star."""
import math

from .kit import Strip, clawd, heart, orbit, poof, puff, spark

W, H, AX = 46, 38, 12
TX = 31                                                  # the tower's left column
BLOCKS = [('b', 'y', 'n'), ('r', 'H', 'R'), ('q', 'W', 'Q'), ('e', 'U', 'E'), ('p', 'H', 'P'), ('f', 'F', 'R')]      # face, light edge, dark edge
BW, BH = 8, 5


def block(c, x, y, k):
    face, lit, dark = BLOCKS[k % len(BLOCKS)]
    x, y = round(x), round(y)
    c.rect(x, y, BW, BH, face), c.rect(x, y, BW, 1, lit), c.rect(x, y, 1, BH, lit), c.rect(x, y + BH - 1, BW, 1, dark), c.rect(x + BW - 1, y, 1, BH, dark)
    mark = [['##', '##'], ['.#', '#.'], ['##', '..'], ['#.', '##'], ['#.', '.#'], ['..', '##']][k % 6]
    c.put(mark, x + 3, y + 2, swap={'#': dark})


JOG = [0, 1, -1, 1, 0, -1]                              # how crooked each one sits
def tower(c, n, lean=0.0):
    for k in range(n): block(c, TX + JOG[k] + lean * (k / max(1, n - 1)) ** 1.5, H - BH * (k + 1), k)


def star(c, x, y):
    c.put(['...q...', '..qFq..', 'qqqFqqq', '.qFFFq.', '.qq.qq.', 'qq...qq'], x, y)


s = Strip('tower_in', W, H, AX, 12, False, 'a box of cubes tips over, he rubs his hands')
for i in range(30):
    c = s.new()
    p = clawd(c, AX, H, eyes='open' if i < 10 else 'happy' if i < 20 else 'angry', look=(1, -1) if 1 < i < 8 else (1, 0) if i < 10 else (0, 0), dy=[0, 3, 4, 3, 0, 0][i - 11] if 11 <= i < 17 else 0,
              la=(0, 5, 2 if i >= 18 and i % 4 < 2 else 4, 3), ra=(0, 5, 2 if i >= 18 and i % 4 < 2 else 4, 3))
    for k in range(6):                                       # they rain down behind him, then wait in a heap on the left
        t = i - 2 - k
        if t >= 0 and i < 26:
            y = min(0, -34 + t * 12 if t < 3 else -1 if t == 3 else 0)
            # the heap sits right of the tower's place until he starts
            block(c, [22, 37, 29, 25, 34, 30][k], H - BH * [1, 1, 1, 2, 2, 3][k] + y, k)
    poof(c, 34, H - 8, 20, 12, i - 24)


def stool(c, h, y=0):
    c.rect(AX - 8, H - h + y, 16, 2, 'u'), c.rect(AX - 8, H - h + 2 + y, 16, 1, 'T')
    for x in (AX - 7, AX + 5): c.rect(x, H - h + 3 + y, 2, h - 3, 'T')
    c.rect(AX - 5, H - 4 + y, 10, 1, 't')


def put_block(n):
    """He places cube number n (0 based) on the n already there."""
    s = Strip(f'tower_{n + 1}', W, H, AX, 8, False, f'cube {n + 1}: he picks it up, aims, tongue out, and lets go ever so gently')
    up = 8 if n >= 4 else 0                                 # on a stool for the last two
    N = 24
    for i in range(N):
        c = s.new()
        q = min(1, max(0, (i - 6) / 7))                     # raising
        placed = i >= 16
        reach = round(BH * n * q)
        lean = 0 if i < 15 else [.8, -.8, .6, -.6, .3, 0, 0, 0, 0][i - 15] * (n >= 2) * (1 + n / 4)
        tower(c, n, lean)
        hop = ([0, 5, 10, 9][i] if i < 4 else [9, 6, 2, 0][i - 20] if i >= 20 else 8) if up else 0
        if up and 1 <= i < 22: stool(c, up)
        tip = 1 if n >= 2 and 9 <= i < 18 else 0
        eyes, look, mouth = ('open', (1, 1), None) if i < 6 else ('angry', (1, -1 if n > 2 else 0), 'tongue') if i < 16 else ('wide', (1, -1 if n > 2 else 0), 'o') if i < 20 else ('happy', (0, 0), 'smile')
        p = clawd(c, AX, H, eyes=eyes, look=look, mouth=mouth, la='low' if i < 16 else 'out', ra='none', sx=1 + (1 if 8 <= i < 18 else 0), dy=hop + tip)
        # the arm: from his side up to the cube
        cy = H - BH - reach
        if not placed:
            x = [20, 20, 20, 20, 21, 21, 21][i] if i < 7 else 21 + round((TX + JOG[n] - 21) * max(0, min(1, (i - 10) / 4)))
            y = cy - (2 if i < 15 else 0) - (1 if i % 2 and 9 < i < 14 else 0)
            if i < 3: poof(c, 24, H - 3, 8, 6, i)
            if up and i < 4: poof(c, AX, H - 4, 14, 6, i)
            if i >= 2: block(c, x, y, n)
            ay = min(p['top'] + 7, y + 2)
            c.rect(AX + 8, ay, max(2, x - AX - 8), 3, '#')
            if ay < p['top'] + 5: c.rect(AX + 7, ay, 3, p['top'] + 8 - ay, '#')
        else:
            block(c, TX + JOG[n] + lean, H - BH * (n + 1), n)
            k = i - 16
            if k < 3:
                ay = min(p['top'] + 7, H - BH * (n + 1) + 2)
                c.rect(AX + 8, ay, max(2, TX - AX - 9 - k * 4), 3, '#')
                if ay < p['top'] + 5: c.rect(AX + 7, ay, 3, p['top'] + 8 - ay, '#')
            else: c.rect(p['left'] + 15, p['top'] + 4, 4, 3, '#')
        if 16 <= i < 19 and n == 0: puff(c, TX - 2, H - 2, 1, 'W', None)
        if i >= 19 and up and i < 23: poof(c, AX, H - 4, 14, 6, i - 19)
        if i >= 19: c.px(p['left'] - 2, p['top'] + i - 20, 'y'), c.px(p['left'] - 2, p['top'] + i - 19, 'y')                 # phew
for n in range(6): put_block(n)

for n in (4, 6):
    s = Strip(f'tower_wobble_{n}', W, H, AX, 10, False, 'it sways... he holds his breath, arms out, not a move')
    for i in range(26):
        c = s.new()
        amp = [0, 1, 2, 3, 3, 4, 4, 4, 3, 3, 2, 2, 1, 1][min(13, i // 2)]
        tower(c, n, math.sin(i * .9) * amp)
        p = clawd(c, AX, H, eyes='wide' if i < 22 else 'shut', look=(1, -1 if i % 14 < 7 else 0), mouth='wavy' if i < 22 else 'o', la='out', ra='out', sx=0, dy=0)
        for k in range(2):
            q = (i + k * 3) % 6
            if i < 22: c.px(p['left'] + (-2 if k else 17), p['top'] - 1 + q, 'y')
        if i >= 22: puff(c, AX + 12 + (i - 22), p['top'] + 5, 1 if i < 24 else 0, 'W', None)

s = Strip('tower_fall_5', W, H, AX, 12, False, 'down it comes! Cubes bounce everywhere, one on his head; he laughs it off')
for i in range(50):
    c = s.new()
    if i < 6: tower(c, 5, [1, 2, 4, 6, 8, 10][i])
    p_kw = dict(eyes='wide', look=(1, -1), mouth='O') if i < 8 else dict(eyes='squeeze', mouth='wavy', la='up', ra='up', crouch=2) if i < 20 else dict(eyes='x', flat=2, mouth='wavy') if i < 28 else dict(eyes='open', look=(0, -1)) if i < 34 else dict(eyes='happy', mouth='D', dy=i % 2)
    if i >= 13 and i < 16: p_kw['flat'] = 2
    p = clawd(c, AX, H, **p_kw)
    if i >= 6:
        for k in range(5):
            if k == 4:                                       # this one is for him
                t = i - 6
                if t < 7: x, y = TX - 4 - t * 3.0, 8 - math.sin(t / 7 * 3.14) * 6 + t * 1.2
                elif i < 30: x, y = p['left'] + 4 + (1 if i % 6 < 3 and i >= 28 else 0), p['top'] - BH
                else:
                    u = i - 30
                    x, y = p['left'] + 4 + min(17, u * 2.6), min(H - BH, H - 16 - BH - 3 * u + .9 * u * u) if u < 9 else H - BH
                block(c, x, y, k)
                continue
            t = (i - 6) * .9
            vx = [1.3, -.5, 1.0, .2][k]
            y0, vy = H - BH * (k + 1), -1.6 - k * .3
            y = y0 + vy * t + .42 * t * t
            x = TX + [1, 3, 5, 8][k] + vx * min(t, 10)
            floor = H - BH
            if y > floor:                                     # one small bounce, then still
                t2 = t - (-vy + math.sqrt(vy * vy + 4 * .42 * (floor - y0))) / (2 * .42)
                y = min(floor, floor - 2.2 * t2 + .42 * t2 * t2) if t2 < 5.3 else floor
                x = TX + [1, 3, 5, 8][k] + vx * min(t, 10)
            block(c, max(20, min(W - BW, x)), y, k)
        if 8 <= i < 14:
            for k in range(3): puff(c, 24 + k * 8 + (i - 8) * (k - 1), H - 2 - (i - 8) // 2, [2, 3, 2, 2, 1, 0][i - 8])
    if 20 <= i < 28:
        orbit(c, AX, p['top'] - 2, i * .9, 10, size=i % 2)
    if i >= 42: poof(c, 34, H - 6, 22, 12, i - 42)
    if i >= 44:
        for j in range(H):
            for a in range(AX + 12, W): c.g[j][a] = '.'
        poof(c, 34, H - 6, 22, 12, i - 42)

s = Strip('tower_done', W, H, AX, 10, False, 'a gold star on the top, he steps back, so proud; then it all goes in a puff')
for i in range(50):
    c = s.new()
    if i < 38: tower(c, 6, 0)
    if i < 10:
        q = min(1, i / 6)
        hop = [0, 0, 3, 8, 12, 13, 12, 8, 3, 0][i]
        p = clawd(c, AX, H, eyes='angry' if i < 6 else 'happy', look=(1, -1), mouth='tongue' if i < 6 else 'D', la='out', ra='none' if i < 8 else 'out', dy=hop, sx=1)
        sx, sy = (21 + round((TX + 1 - 21) * q), p['top'] - 5) if i < 6 else (TX, H - BH * 6 - 6)
        if i < 8: c.rect(p['left'] + 15, p['top'] - 1, max(3, sx - p['left'] - 13) if i < 6 else 4, 3, '#')
        star(c, sx, max(2, sy) if i >= 6 else sy)
    elif i < 38:
        k = i - 10
        star(c, TX, H - BH * 6 - 6)
        hop = [0, 3, 5, 5, 3, 0, 0, 0][k % 8] if k < 16 else 0
        clawd(c, AX, H, eyes='star' if k < 16 else 'happy', mouth='D' if k < 16 else 'smile', la='high' if k < 16 and hop else (0, 6, 2, 3) if k >= 16 else 'out', ra='high' if k < 16 and hop else (0, 6, 2, 3) if k >= 16 else 'out', dy=hop, sx=-1 if k >= 16 else 0, flat=0)
        for n in range(3):
            t = (k + n * 4) % 12
            if t < 6: spark(c, TX + [-4, 11, 3][n], [4, 8, 24][n], [0, 1, 2, 2, 1, 0][t], 'q')
        if k >= 18: heart(c, AX + 10, 12 - (k - 18) // 3, big=k > 20)
    else:
        k = i - 38
        clawd(c, AX, H, eyes='happy' if k < 7 else 'open')
        if k < 1: tower(c, 6, 0); star(c, TX, H - BH * 6 - 6)
        poof(c, TX + 4, 10, 10, 14, k), poof(c, TX + 4, 27, 12, 18, k)
