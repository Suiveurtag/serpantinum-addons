"""Gardening: a seed, watering and waiting, a sprout, a stem, then a sunflower or a tulip."""
import math

from .kit import Strip, clawd, heart, note, poof, puff, spark

W, H, AX = 46, 33, 13
PX = 35                      # the middle of the pot
HAT = '''
.......UUUUUU.......
.....UUUUUUUUUU.....
.....uUUUUUUUUu.....
.....rrrrrrrrrr.....
.UUUUUUUUUUUUUUUUUU.
uuuuuuuuuuuuuuuuuuuu'''
POT = '''
WyyyyyyyyyyW
bbbbbbbbbbbb
.bybbbbbbbn.
.bybbbbbbnn.
.wwwwwwwwwl.
..bybbbbnn..
..bbbbbnnn..'''
CAN = '''
...AAAAA......
..A.....A...aa
.aaaaaaaaa.aa.
.aWaaaaaaAaa..
.aWaaaaaaAa...
.aaaaaaaaA....
..AAAAAAA.....'''
POUR = '''
....AAA.......
...A..aaa.....
..A.aaaaaaa...
..AaaWaaaaaa..
...aaaaaaaAa..
....aaaaaA.aa.
......aaA...aa
........A....a'''
SUN = '''
..qq.qq..
.qFqqqFq.
qFqtttqFq
qqtTtTtqq
.qtttttq.
qqtTtTtqq
qFqtttqFq
.qFqqqFq.
..qq.qq..'''
TULIP = '''
h...h...h
hh.hhh.hh
hhhhHhhhh
hHhhHhhhh
hHhhhhhhR
.hhhhhhR.
..hhhRR..'''
BUTTERFLY = [['bb.bb', 'ybkby', '.y.y.'], ['.b.b.', '.bkb.', '.y.y.'], ['..b..', '..k..', '..y..'], ['.b.b.', '.bkb.', '.y.y.']]


def plant(c, stage, sway=0, flower=None, grow=1.0, open_=1.0):
    """0 soil, 1 sprout, 2 stem with leaves and a bud, 3 in bloom (flower: sun | tulip). grow 0..1 stretches stage 2, open_ 0..1 the petals."""
    base = H - 8
    if stage == 1:
        n = max(1, round(3 * grow))
        c.rect(PX, base - n, 1, n, 'E')
        if grow > .6:
            c.put(['ee...ee', '.eeeee.'], PX - 3 + sway, base - n - 2)
            c.px(PX - 3 + sway, base - n - 2, 'E')
        return (PX, base - n - 2)
    if stage >= 2:
        n = 3 + round(9 * grow)
        tip = (PX, base)
        for k in range(n):
            x = PX + round(sway * (k / 12) ** 2)
            c.px(x, base - 1 - k, 'E'), c.px(x + 1, base - 1 - k, 'e')
            tip = (x, base - 1 - k)
        for k, side in ((3, -1), (6, 1), (9, -1)):
            if n > k + 1:
                x, y = PX + round(sway * (k / 12) ** 2), base - 1 - k
                leaf = ['ee..', 'eeee', '.eee'] if n > k + 3 else ['ee']
                c.put(leaf, x - len(leaf[0]) if side < 0 else x + 2, y - 1, flip=side > 0)
        if stage == 2:
            if grow > .5: c.put(['.EE.', 'EeeE', 'EeeE', '.EE.'] if grow > .85 else ['.E.', 'EeE'], tip[0] - 1, tip[1] - (4 if grow > .85 else 2))
        else:
            art = (SUN if flower == 'sun' else TULIP).strip('\n').split('\n')
            h, w = len(art), len(art[0])
            if open_ < 1:
                keep = max(1, round(h / 2 * open_))
                art = [''.join(ch if abs(i - w // 2) <= keep and abs(j - h // 2) <= keep else '.' for i, ch in enumerate(r)) for j, r in enumerate(art)]
            c.put(art, tip[0] - w // 2 + 1, tip[1] - h + (3 if flower == 'sun' else 1))
        return tip


def pot(c, y=0, flat=0):
    c.put(POT, PX - 6, H - 7 + y)
    c.rect(PX - 5, H - 8 + y, 10, 1, 't')
    c.px(PX - 3, H - 8 + y, 'T'), c.px(PX + 2, H - 8 + y, 'T')


def him(c, hat=0, **kw):
    p = clawd(c, AX, H, body='B', **kw)
    c.put(HAT, p['left'] - 2, p['top'] - 5 - hat)
    return p


def butterfly(c, x, y, t):
    c.put(BUTTERFLY[t % 4], x - 1, y)


s = Strip('garden_in', W, H, AX, 10, False, 'a straw hat, a flower pot, a seed tossed into the soil and patted down')
for i in range(34):
    c = s.new()
    eyes, look, la, ra, dy, flat = 'open', (0, 0), 'out', 'out', 0, 0
    if i < 5: look = (0, -1) if i else (0, 0)
    elif i == 5: eyes, flat = 'squeeze', 1
    elif i < 8: eyes = 'happy'
    elif i < 12: look = (1, 0)
    elif i < 15: look, ra = (1, 1), (0, 3, 4, 3)                  # shows the seed
    elif i < 17: look, ra = (1, 0), 'up'
    elif i < 21: look, ra = (1, 1), 'out'
    elif i < 30: look, ra, eyes = (1, 1), (0, 6 + (i % 2) * 2, 7, 3), 'open'
    else: eyes = 'happy'
    p = him(c, hat=[40, 22, 12, 5, 1, 0][min(5, i)], eyes=eyes, look=look, la=la, ra=ra, dy=dy, flat=flat, sx=1 if 21 <= i < 30 else 0)
    if i >= 7:
        y = [-30, -16, -5, 0, -2, 0][min(5, i - 7)]
        pot(c, y)
        if i in (10, 11, 12):
            for x in (PX - 9, PX + 9): puff(c, x + (-1 if x < PX else 1) * (i - 10), H - 2 - (i - 10), [2, 1, 0][i - 10])
    if 12 <= i < 15: c.rect(p['rh'][0] + 1, p['rh'][1] - 2, 2, 2, 'u')
    elif 15 <= i < 20:
        q = (i - 15) / 4
        c.rect(26 + q * 9, 17 - math.sin(q * 3.14) * 9 + q * 8, 2, 2, 'u')
    if 21 <= i < 30 and i % 2:
        for dx in (-5, 5): c.px(PX + dx, H - 10, 't'), c.px(PX + dx * 1.3, H - 11, 'T')

# --- watering, for each size of the plant
for stage in (0, 1, 2):
    s = Strip(f'garden_water_{stage}', W, H, AX, 10, False, 'out comes the watering can, a long pour over the pot, then it goes away')
    for i in range(34):
        c = s.new()
        plant(c, stage, sway=(1 if i % 4 < 2 else 0) if 8 <= i < 28 else 0)
        pot(c)
        pour = 7 <= i < 29
        lift = [0, 3, 6, 8][min(3, max(0, i - 4))] if i < 30 else [6, 3, 0, 0][i - 30]
        eyes, look = ('open', (1, 0)) if i < 12 else ('happy', (0, 0)) if i < 24 else ('open', (1, 1))
        p = him(c, eyes=eyes, look=look, la='low', ra=(0, 5 - lift // 2, 4, 3) if i > 1 else 'out', sx=1 if pour else 0, hat=0)
        if 2 <= i < 32:
            cx, cy = p['left'] + 18, p['top'] + 6 - lift
            if pour:
                wob = i % 2
                c.put(POUR, cx - 4, cy - 1 + wob)
                for k in range(8):                               # the water: an arc of drops onto the soil
                    q = ((i * 2 + k * 2) % 16) / 16
                    x, y = cx + 9 + q * 4, cy + 7 + wob + q * q * (H - 9 - cy - 7)
                    if y < H - 8 and i > 8: c.px(x, y, 'y'), c.px(x, y - 1, 'b' if k % 2 else 'y')
                if i > 10:
                    for k in (-4, -1, 2, 4): c.px(PX + k + i % 2, H - 9 - (i + k) % 2, 'y')
            else: c.put(CAN, cx - 2, cy)
            c.rect(p['left'] + 16, p['top'] + 5 - lift // 2, 5, 3, 'B')

# --- waiting beside it
for stage in (0, 1, 2):
    s = Strip(f'garden_wait_{stage}', W, H, AX, 6, True, 'he sits beside the pot and watches it, blinks, tilts his head')
    for i in range(24):
        c = s.new()
        sway = [0, 0, 1, 1, 1, 0, 0, 0, -1, -1, -1, 0][i // 2 % 12] if stage else 0
        plant(c, stage, sway=sway); pot(c)
        eyes = 'shut' if i in (7, 19) else 'open'
        lean = 1 if 10 <= i < 18 else 0
        him(c, eyes=eyes, look=(1, 1) if i < 12 else (1, 0), legs='sit', la='low', ra='low', sx=lean)
        if stage == 0 and 12 <= i < 18: c.put(['.hh.', 'h..h', '..h.', '.h..', '....', '.h..'], 26, 10 - (i - 12) // 3, swap={'h': 'w'})
        if stage == 2:
            q = i / 24 * 6.283
            butterfly(c, round(PX - 2 + math.cos(q) * 7), round(8 + math.sin(q * 2) * 3), i)

s = Strip('garden_sing', W, H, AX, 8, False, 'he sings to the plant: notes drift over it and it dances')
for i in range(32):
    c = s.new()
    on = 2 <= i < 29
    plant(c, 1, sway=[0, 1, 1, 0, -1, -1][i // 2 % 6] if on else 0); pot(c)
    him(c, eyes='calm' if on else 'happy', mouth=('O' if i % 8 < 4 else 'o') if on else 'smile', la='up' if on and i % 8 < 4 else 'out', ra='out' if i % 8 < 4 else 'mid', sx=[0, 1, 1, 0, -1, -1, 0, 0][i % 8] if on else 0)
    if on:
        for k, ch in enumerate('hqby'):
            q = ((i + k * 6) % 24) / 24
            if i - 2 >= k * 3 and q < .92: note(c, round(22 + q * 15), round(15 - q * 11 + math.sin(q * 12 + k) * 1.5), ch, k % 2)

# --- growing
s = Strip('garden_sprout', W, H, AX, 10, False, 'the soil stirs, a sprout pops out, he jumps for joy')
for i in range(30):
    c = s.new()
    shake = 4 <= i < 12
    g = 0 if i < 12 else [.4, .8, 1.3, 1][min(3, i - 12)]
    if g: plant(c, 1, grow=g, sway=[0, 0, 1, -1, 1, 0][min(5, i - 12)])
    pot(c)
    if shake:
        for k in range(4): c.px(PX - 4 + k * 3 + i % 2, H - 9 - (i + k) % 3, 't' if k % 2 else 'T')
    if 12 <= i < 17:
        for dx, dy in ((-5, -4), (5, -4), (-3, -7), (4, -7)): c.px(PX + dx * (1 + (i - 12) * .25), H - 10 + dy + (i - 12), 'q' if i % 2 else 't')
    k = i - 15
    hop = [0, 4, 6, 7, 6, 4, 0, 0, 3, 5, 3, 0][k] if 0 <= k < 12 else 0
    eyes, look = ('open', (1, 1)) if i < 5 else ('wide', (1, 1)) if i < 12 else ('shine', (1, 0)) if i < 15 else ('happy', (0, 0))
    him(c, hat=1 if hop > 5 else 0, eyes=eyes, look=look, mouth='D' if i >= 15 else 'o' if 8 <= i < 15 else None, dy=hop, la='high' if hop else 'out', ra='high' if hop else 'out', legs='wide' if hop > 3 else 'stand', sx=1 if 5 <= i < 12 else 0)

s = Strip('garden_grow', W, H, AX, 10, False, 'the sprout shoots up, leaf after leaf, to a fat bud; he follows it with his eyes')
for i in range(34):
    c = s.new()
    g = 0 if i < 5 else min(1, (i - 5) / 18 + (.04 if i % 4 < 2 else 0))
    if i < 5: plant(c, 1, sway=i % 2)
    else: plant(c, 2, grow=g, sway=[0, 1, 0, -1][i // 2 % 4] if i < 25 else 0)
    pot(c)
    if 5 <= i < 24 and i % 3 == 0: spark(c, PX - 7 + (i * 5) % 15, H - 14 - i // 2, 1, 'q')
    up = min(1, max(0, (i - 8) // 6))
    him(c, eyes='wide' if 6 <= i < 24 else 'happy' if i >= 27 else 'open', look=(1, 1 - 2 * up) if i < 24 else (1, -1) if i < 27 else (0, 0), mouth='o' if 8 <= i < 24 else 'smile' if i >= 27 else None,
        la='up' if 14 <= i < 26 else 'out', ra='up' if 14 <= i < 26 else 'out')

# --- blooming, then enjoying it: a sunflower or a tulip
for kind in ('sun', 'tulip'):
    petal = 'q' if kind == 'sun' else 'h'
    s = Strip(f'garden_bloom_{kind}', W, H, AX, 10, False, 'the bud trembles and bursts open in a shower of glints')
    for i in range(34):
        c = s.new()
        if i < 10: plant(c, 2, sway=(1 if i % 2 else -1) if i >= 4 else 0)
        else: plant(c, 3, flower=kind, open_=[.3, .6, 1, 1][min(3, i - 10)], sway=[2, -2, 1, -1, 0][min(4, max(0, i - 12))])
        pot(c)
        if 10 <= i < 22:
            k = i - 10
            for n in range(8):
                a = n / 8 * 6.283 + .3
                x, y = PX + math.cos(a) * (4 + k * 1.3), 11 + math.sin(a) * (4 + k * .9)
                if k < 9: c.px(x, y, petal if n % 2 else 'W')
            if k % 3 == 0: spark(c, PX - 9 + (k * 7) % 19, 4 + (k * 5) % 12, 2, 'q')
        hop = [0, 3, 5, 5, 3, 0, 0, 0][(i - 14) % 8] if 14 <= i < 30 else 0
        him(c, eyes='open' if i < 4 else 'wide' if i < 10 else 'star' if i < 30 else 'happy', look=(1, -1), mouth='o' if 4 <= i < 12 else 'D' if i < 30 else 'smile',
            dy=hop, la='high' if i >= 12 and hop else 'out', ra='high' if i >= 12 and hop else 'out', hat=1 if hop == 5 else 0)
    s = Strip(f'garden_admire_{kind}', W, H, AX, 6, True, 'he sways along with his flower, a butterfly round it')
    for i in range(24):
        c = s.new()
        sw = [0, 1, 1, 2, 1, 1, 0, -1, -1, -2, -1, -1][i // 2 % 12]
        plant(c, 3, flower=kind, sway=sw); pot(c)
        him(c, eyes='happy' if i % 24 < 16 else 'calm', mouth='smile', sx=1 if sw > 0 else -1 if sw < 0 else 0, la='out' if sw >= 0 else 'mid', ra='mid' if sw >= 0 else 'out')
        q = i / 24 * 6.283
        butterfly(c, round(PX - 1 + math.cos(q) * 9), round(9 + math.sin(q * 2) * 4), i)
    s = Strip(f'garden_out_{kind}', W, H, AX, 10, False, 'he leans over to smell it, a heart, then the garden goes')
    for i in range(38):
        c = s.new()
        if i < 24:
            plant(c, 3, flower=kind, sway=-1 if 3 <= i < 18 else 0); pot(c)
            sniff = 4 <= i < 14
            him(c, eyes='calm' if sniff else 'happy' if i >= 14 else 'open', look=(1, 0), mouth='smile' if i >= 14 else None, sx=3 if sniff else 1 if i < 18 else 0,
                la='low' if sniff else 'out', ra='low' if sniff else 'out', dy=1 if sniff and i % 4 < 2 else 0)
            if i >= 13: heart(c, 22, 8 - (i - 13) // 2, 'h', big=i > 14)
        else:
            k = i - 24
            p = clawd(c, AX, H, body='B', eyes='happy' if k < 9 else 'open')
            if k < 4: c.put(HAT, p['left'] - 2, p['top'] - 5)
            if k < 1: plant(c, 3, flower=kind); pot(c)
            poof(c, PX, 18, 14, 22, k); poof(c, AX, p['top'] - 3, 18, 6, k - 3)
