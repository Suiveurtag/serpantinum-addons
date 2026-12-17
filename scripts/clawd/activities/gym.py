"""Weights: light repetitions, the big plates that fall on him, a drink, and the lift at last."""
from .kit import Strip, clawd, orbit, poof, puff, spark

W, H, AX = 44, 32, 22


def barbell(c, cy, heavy=False, bend=0, tilt=0):
    """The bar centred on him at row cy, light plates or the big ones; bend: the ends sag, tilt: one side lower."""
    half = 17 if heavy else 15
    for x in range(-half, half + 1):
        sag = round(bend * (abs(x) / half) ** 2 + tilt * x / half)
        c.px(AX + x - (1 if x > 0 else 0), cy + sag, 'l'), c.px(AX + x - (1 if x > 0 else 0), cy + 1 + sag, 'g')
    for side in (-1, 1):
        sag = round(bend + tilt * side)
        sizes = [(5, 'R', 'r'), (4, 'n', 'b'), (3, 'G', 'g')] if heavy else [(3, 'n', 'b'), (2, 'G', 'g')]
        for k, (r, dark, lit) in enumerate(sizes):
            x = AX + side * (half - 6 + k * 2) - (1 if side > 0 else 0)
            c.rect(x, cy + sag - r + 1, 2, 2 * r, lit), c.rect(x + (1 if side > 0 else 0), cy + sag - r + 1, 1, 2 * r, dark)


def band(c, p, flap=0):
    """The red headband, its knot trailing on the left."""
    c.rect(p['left'], p['top'] + 1, 16, 1, 'r')
    c.px(p['left'] - 1, p['top'] + 1, 'R'), c.px(p['left'] - 2, p['top'] + 2 - flap, 'r'), c.px(p['left'] - 3, p['top'] + 3 - flap, 'R')


def lifter(c, bar=None, heavy=False, bend=0, tilt=0, flap=0, **kw):
    """bar = rows above his feet's floor of the bar's centre: his arms reach for it."""
    if bar is None:
        p = clawd(c, AX, H, **kw)
    else:
        p = clawd(c, AX, H, la='none', ra='none', **kw)
        cy = H - bar
        for side in (-1, 1):
            x = p['left'] - 3 if side < 0 else p['left'] + 16
            sag = round(tilt * side * .6)
            lo, hi = sorted((p['top'] + 6, cy + sag))
            c.rect(x, lo - 1, 3, hi - lo + 3, '#')
    band(c, p, flap)
    if bar is not None:
        barbell(c, H - bar, heavy, bend, tilt)
        for side in (-1, 1): c.rect(p['left'] - 3 if side < 0 else p['left'] + 16, H - bar - 1 + round(tilt * side * .6), 3, 3, '#')
    return p


def sweat(c, p, i, n=2):
    for k in range(n):
        q = (i + k * 4) % 8
        if q < 6: c.px(p['left'] + (-2 - q // 2 if k % 2 == 0 else 17 + q // 2), p['top'] - 1 + q - 3, 'y'), c.px(p['left'] + (-2 - q // 2 if k % 2 == 0 else 17 + q // 2), p['top'] + q - 3, 'b')


def rest(heavy):
    """The height of the bar's middle when it lies on the floor."""
    return 6 if heavy else 4


s = Strip('gym_in', W, H, AX, 12, False, 'he ties a red headband, a barbell lands in front of him with a thud, he warms up')
for i in range(40):
    c = s.new()
    if i < 10:
        p = clawd(c, AX, H, eyes='open' if i < 2 else 'angry', la='up' if 2 <= i < 8 else 'out', ra='up' if 2 <= i < 8 else 'out')
        if i >= 4: band(c, p, flap=i % 2)
    elif i < 20:
        k = i - 10
        y = [-30, -18, -7, 0, -2, 0][min(5, k)]
        hop = [0, 0, 0, 0, 3, 4, 2, 0, 0, 0][k]
        p = clawd(c, AX, H, eyes='open' if k < 3 else 'wide' if k < 7 else 'open', look=(0, -1) if k < 3 else (0, 1), dy=hop, la='up' if 3 < k < 7 else 'out', ra='up' if 3 < k < 7 else 'out')
        band(c, p, flap=1 if hop else 0)
        barbell(c, H - rest(False) + y)
        if 3 <= k < 7:
            for side in (-1, 1): puff(c, AX + side * (14 + (k - 3) * 2), H - 2 - (k - 3), [3, 2, 1, 0][k - 3])
    else:
        k = i - 20                                                 # warming up: side bends, arm circles
        side = 1 if k % 8 < 4 else -1
        p = clawd(c, AX, H, eyes='angry' if k > 15 else 'open', sx=2 * side, la='high' if side > 0 else 'low', ra='low' if side > 0 else 'high')
        band(c, p, flap=1 if k % 4 < 2 else 0)
        barbell(c, H - rest(False))


def lift(name, heavy, about):
    s = Strip(name, W, H, AX, 10, False, about)
    top = 21
    low = rest(heavy)
    path = [low] * 3 + [low + 1, low + 2, 8, 9, 9, 9] + [13, 18, top] + [top] * (9 if heavy else 5) + [18, 13, 9, 8, low, low, low]
    n = len(path)
    for i, b in enumerate(path):
        c = s.new()
        up = b >= 18
        grunt = 3 <= i and b > low
        crouch = 3 if b <= low + 2 else 1 if b in (8, 9) else 0
        shake = (i % 2) if up and heavy else 0
        kw = dict(eyes='open' if i < 2 else 'squeeze' if grunt and not (up and not heavy and i > 12) and i < n - 4 else 'happy' if up else 'angry', look=(0, 1),
                  mouth='line' if grunt and not up else 'D' if up and not heavy and i > 12 else 'wavy' if up else None, crouch=crouch, flat=1 if i in (4, 5) and heavy else 0)
        p = lifter(c, bar=b + (0 if not shake else 1), heavy=heavy, bend=(2 if heavy else 1) if b > low + 1 and i % 4 < 3 else 0, flap=1 if grunt and i % 2 else 0, legs='wide' if up else 'stand', tilt=(1 if i % 4 < 2 else -1) if up and heavy else 0, **kw)
        if grunt: sweat(c, p, i, 2 if heavy else 1)
        if up and heavy and i % 2: c.put(['.h', 'h.'], p['left'] + 14, p['top'] - 3), c.put(['h.', '.h'], p['left'], p['top'] - 3)
        if i in (n - 3, n - 2, n - 1):
            for side in (-1, 1): puff(c, AX + side * (15 + (i - n + 3) * 2), H - 2 - (i - n + 3), [2, 1, 0][i - n + 3])
lift('gym_lift', False, 'one repetition: down, to the chest, overhead with a smile, back to the floor')
lift('gym_heavy', True, 'the big plates go up at last: trembling, sweating, held, then dropped with a crash')

s = Strip('gym_pant', W, H, AX, 8, True, 'out of breath between two sets, drops of sweat')
for i in range(16):
    c = s.new()
    br = [0, 0, 1, 1, 1, 1, 0, 0][i % 8]
    p = clawd(c, AX, H, eyes='shut' if i % 16 < 12 else 'half', mouth='O' if i % 8 < 4 else 'o', flat=br, la='low', ra='low')
    band(c, p)
    barbell(c, H - rest(False)); sweat(c, p, i, 2)

s = Strip('gym_swap', W, H, AX, 10, False, 'he eyes the bar, claps chalk on his hands: the big plates are on')
for i in range(26):
    c = s.new()
    clap = 12 <= i < 22
    p = clawd(c, AX, H, eyes='open' if i < 4 else 'angry', look=(0, 1) if i < 4 else (0, 0), la=(0, 4 if clap and i % 4 < 2 else 5, 2 if clap and i % 4 < 2 else 4, 3), ra=(0, 4 if clap and i % 4 < 2 else 5, 2 if clap and i % 4 < 2 else 4, 3))
    band(c, p, flap=1 if clap and i % 4 < 2 else 0)
    if clap and i % 4 < 2: c.rect(p['left'] + 6, p['top'] + 5, 4, 3, 's'); [c.px(AX - .5 + d * (3 + i % 4), p['top'] + 9 - abs(d) * (2 + i % 4), 'W') for d in (-3, -2, -1, 1, 2, 3)]
    barbell(c, H - rest(i >= 6), heavy=i >= 6)
    for side in (-1, 1): poof(c, AX + side * 15, H - 7, 6, 8, i - 4)

s = Strip('gym_fail', W, H, AX, 10, False, 'too heavy: halfway up he shakes, turns red, and it all comes down on the floor with him')
for i in range(46):
    c = s.new()
    low = rest(True)
    if i < 24:
        b = low if i < 3 else low + [0, 1, 0, 1, 1, 0, 1, 2, 2, 3, 2, 3, 3, 2, 3, 3, 2, 2, 1, 0, 0][i - 3]
        p = lifter(c, bar=b, heavy=True, bend=2 if b > low else 0, tilt=(1 if i % 2 else -1) if b > low + 2 else 0, flap=i % 2, eyes='angry' if i < 5 else 'squeeze', look=(0, 1), mouth=None, crouch=3 if i < 10 else 1, flat=1 if i % 4 < 2 and i > 5 else 0)
        if i > 5: sweat(c, p, i, 2)
        if i > 12:
            for x in (1, 13): c.rect(p['left'] + x, p['top'] + 4, 2, 1, 'r')                      # blushing with the effort
    elif i < 38:
        k = i - 24
        p = clawd(c, AX, H, legs='sit', eyes='x' if k < 9 else 'sad' if k < 12 else 'open', mouth=None, flat=3 if k < 2 else 2 if k < 11 else 0, la='low', ra='low', look=(0, 1))
        band(c, p)
        barbell(c, H - low - ([0, 1, 0][k] if k < 3 else 0), heavy=True)
        if k < 5:
            for side in (-1, 1): puff(c, AX + side * (14 + k * 2), H - 2 - k, [3, 3, 2, 1, 0][k]); puff(c, AX + side * (8 + k * 2), H - 1 - k // 2, [2, 2, 1, 1, 0][k])
        elif k < 11:                                               # two stars round his head
            orbit(c, AX, p['top'] - 3, k * .9, 9, size=k % 2)
    else:
        p = clawd(c, AX, H, eyes='angry', la='out', ra='out', dy=1 if i == 38 else 0)
        band(c, p, flap=i % 2); barbell(c, H - low, heavy=True)

s = Strip('gym_drink', W, H, AX, 8, False, 'a long drink from his bottle, a satisfied breath')
for i in range(30):
    c = s.new()
    drink = 5 <= i < 20
    p = clawd(c, AX, H, eyes='open' if i < 4 else 'calm' if drink else 'happy', look=(1, 0), mouth='O' if 20 <= i < 24 else 'smile' if i >= 24 else None, la='low', ra=(0, 5, 4, 3) if i < 3 or i > 24 else 'none')
    band(c, p)
    barbell(c, H - rest(True), heavy=True)
    if 2 <= i < 26:
        if drink:                                              # tipped up to his mouth, the level going down
            x, y = p['left'] + 9, p['top'] + 1
            bottle = ['......GG.', '.....yyyy', '....yyyyy', '...yyyyy.', '..yyyyy..', '.Gyyyy...', 'GG.yy....']
            c.put(bottle, x, y - 1 + (i % 4 < 2))
            c.rect(p['left'] + 15, p['top'] + 3, 4, 4, '#')
        else:
            x, y = p['left'] + 18, p['top'] + (1 if i < 20 else 2)
            c.put(['.GG.', '.GG.', 'yyyy', 'yyyy', 'yWyy', 'yyyy', 'bbbb'] if i < 5 else ['.GG.', '.GG.', 'WWWW', 'WWWW', 'WWWW', 'yyyy', 'bbbb'], x, y)
            c.rect(p['left'] + 16, p['top'] + 5, 3, 3, '#')
    if 20 <= i < 24: puff(c, p['left'] + 12 + (i - 20) * 2, p['top'] + 4, 1 if i < 22 else 0, 'W', None)

s = Strip('gym_flex', W, H, AX, 10, False, 'he flexes left and right, glints on his arms, a kiss on the biceps, then the gym goes')
for i in range(50):
    c = s.new()
    if i < 34:
        side = (i // 8) % 2
        pump = i % 8 in (3, 4, 5)
        big = (0, 1, 5, 5) if pump else (0, 2, 4, 4)
        p = clawd(c, AX, H, eyes='happy' if i % 16 < 12 else 'wink', mouth='D' if pump else 'smile', la=big if side == 0 else 'low', ra=big if side else 'low', sx=-1 if side == 0 else 1, flat=0, dy=1 if pump else 0)
        x = p['left'] - 4 if side == 0 else p['left'] + 17
        c.rect(x + (0 if side == 0 else 1), p['top'] - 4, 3, 7, '#')                                # the forearm up
        band(c, p, flap=1 if pump else 0)
        barbell(c, H - rest(True), heavy=True)
        if pump: spark(c, x + 1 + (-3 if side == 0 else 4), p['top'] - 2, [1, 2, 1][i % 8 - 3], 'q')
    else:
        k = i - 34
        p = clawd(c, AX, H, eyes='happy' if k < 9 else 'open')
        if k < 4: band(c, p)
        if k < 1: barbell(c, H - rest(True), heavy=True)
        poof(c, AX - 14, H - 6, 12, 10, k), poof(c, AX + 14, H - 6, 12, 10, k)
        if 3 <= k < 8: poof(c, AX, p['top'] + 1, 16, 3, k - 3)
