"""Painting: three pictures, each in four sessions at the easel with a look from afar in between."""
from .kit import Strip, clawd, heart, poof, puff, spark

W, H, AX = 51, 29, 16
BX, BY = 32, 7               # the board's corner (18 x 13), the picture is 14 x 10 inside it
BERET = '''
........R......
....rrrrRrrr...
..rrrrrrrrrrrr.
.rrWrrrrrrrrrrr
.RRrrrrrrrrrRR.'''
PALETTE = '''
..uuuuu..
.uruquuu.
uuuuubuuu
ueuu..uuu
.uuuu.uu.'''
PICTURES = {
    'duck': '''
yyyyyyyyyyyyyy
yyWWyyyyyyyFFy
yWWWWyyyyyyFFy
yyyyyyyqqqyyyy
yyyyyyyqoqffyy
yqyyyyyqqqyyyy
yqqqqqqqqqyyyy
bbqqqqqqqbbbbb
bbbqqqqqbbbWWb
bWWbbbbbbbbbbb''',
    'sunset': '''
PPPPPPPPPPPPPP
pppppppppppppp
phhhhhhhhhhhhp
hhhhhFFFFhhhhh
fffFFFFFFFFfff
fffFFFFFFFFfff
nnnnqqqqqqnnnn
nnnnnqqqqnnnnn
nbbnnnqqnnnbbn
nnnnnbqnnnnnnn''',
    'self': '''
eeeeeeeeeeeeee
eeeBBBBBBBBeee
eeeBoBBBBoBeee
eeeBoBBBBoBeee
eBBBBBBBBBBBBe
eBBBBBBBBBBBBe
eeeBBBBBBBBeee
eeeBBBBBBBBeee
EEEBEBEEBEBEEE
EEEEEEEEEEEEEE'''}
BACK = {'duck': 'yb', 'sunset': 'Pphfn', 'self': 'eE'}      # the colours of the first layer


def order(name):
    """The cells in the order he paints them: the background in sweeps, then the shapes, then the details."""
    rows = PICTURES[name].strip('\n').split('\n')
    cells = [(x, y, ch) for y, row in enumerate(rows) for x, ch in enumerate(row)]
    sweep = lambda c: (c[1] // 2, c[0] if c[1] // 2 % 2 == 0 else -c[0], c[1])
    back = sorted([c for c in cells if c[2] in BACK[name]], key=sweep)
    rest = [c for c in cells if c[2] not in BACK[name]]
    detail = [c for c in rest if c[2] in 'oWk']
    return back + sorted([c for c in rest if c not in detail], key=sweep) + sorted(detail, key=lambda c: (c[0], c[1]))


def easel(c, name=None, done=0, y=0, board=True):
    c.line(BX + 4, BY + 12 + y, BX + 1, H - 1 + y, 'T'), c.line(BX + 5, BY + 12 + y, BX + 2, H - 1 + y, 't')
    c.line(BX + 13, BY + 12 + y, BX + 16, H - 1 + y, 'T'), c.line(BX + 12, BY + 12 + y, BX + 15, H - 1 + y, 't')
    c.rect(BX + 8, BY - 3 + y, 2, H - BY + y, 'T')
    if board:
        c.rect(BX, BY + y, 18, 13, 'l'), c.rect(BX, BY + y, 17, 12, 'W')
        c.rect(BX + 2, BY + 1 + y, 14, 10, 'w')
        if name:
            for x, yy, ch in order(name)[:done]: c.px(BX + 2 + x, BY + 1 + yy + y, ch)
    c.rect(BX - 1, BY + 13 + y, 20, 1, 'u'), c.rect(BX - 1, BY + 14 + y, 20, 1, 'T')


def painter(c, hat=0, palette=True, **kw):
    p = clawd(c, AX, H, body='B', **{'la': 'low', **kw})
    c.put(BERET, p['left'] + 1, p['top'] - 4 - hat)
    if palette:
        c.put(PALETTE, p['left'] - 6, p['top'] + 6), c.rect(p['left'] - 2, p['top'] + 8, 2, 2, 'B')
    return p


def brush(c, p, x, y, colour='w'):
    """The arm reaches toward (x, y), the brush on it."""
    hx = min(x - 5, p['left'] + 22)
    ey = max(p['top'] + 1, min(p['top'] + 8, y + 1))
    c.rect(p['left'] + 16, ey, max(2, hx - p['left'] - 15), 3, 'B')
    c.line(hx, ey + 1, x - 2, y, 'T'), c.px(x - 1, y, 'l')
    c.px(x, y, colour), c.px(x - 1, y + 1, colour)


s = Strip('paint_in', W, H, AX, 12, False, 'a beret, an easel, a palette: the artist looks at the blank canvas')
for i in range(34):
    c = s.new()
    eyes, look, flat = 'open', (0, 0), 0
    if i < 5: look = (0, -1) if i else (0, 0)
    elif i == 5: eyes, flat = 'squeeze', 1
    elif i < 9: eyes = 'happy'
    elif i < 18: look = (1, 0)
    elif i < 30: look = (1, 0) if i % 8 < 5 else (1, -1)
    else: eyes = 'angry'
    show = i >= 20
    p = painter(c, hat=[30, 20, 11, 4, 0][min(4, i)], palette=show, eyes=eyes, look=look, flat=flat, la='low' if show else 'out', ra='low' if 22 <= i < 30 else 'out')
    if i >= 8:
        easel(c, y=[-32, -18, -6, 0, -1, 0][min(5, i - 8)])
        if i in (11, 12, 13):
            for x in (BX - 2, BX + 19): puff(c, x + (-1 if x < BX + 5 else 1) * (i - 11), H - 2 - (i - 11), [2, 1, 0][i - 11])
    if 18 <= i < 22: poof(c, p['left'] - 2, p['top'] + 8, 8, 5, i - 18)

for name in PICTURES:
    cells = order(name)
    total = len(cells)
    marks = [0, round(total * .3), round(total * .6), round(total * .85), total]
    for part in range(4):                                  # four sessions at the easel
        a, b = marks[part], marks[part + 1]
        s = Strip(f'paint_{name}_{part + 1}', W, H, AX, 8, False, ['first strokes', 'the background fills up', 'the shapes appear', 'the last touches'][part] + f' of the {({"duck": "duck", "sunset": "sunset", "self": "self-portrait"})[name]}')
        n = 36
        for i in range(n):
            c = s.new()
            dipping = i < 4 or 16 <= i < 20                # back to the palette for paint
            q = (i - 4 - (4 if i >= 20 else 0)) / (n - 10) if not dipping else (12 / (n - 10) if i >= 16 else 0)
            q = max(0, min(1, q))
            done = a + round((b - a) * q)
            easel(c, name, done)
            x, y, ch = cells[min(total - 1, max(0, done - 1 if done > a else a))]
            tip = (BX + 2 + x, BY + 1 + y)
            eyes = 'angry' if part == 3 and not dipping else 'shut' if i in (17, 18) else 'open'
            p = painter(c, eyes=eyes, look=(-1, 1) if dipping else (1, -1 if tip[1] < BY + 4 else 0 if tip[1] < BY + 8 else 1), mouth='tongue' if part == 3 and not dipping else None, ra='none', sx=0 if dipping else 1 if x < 8 else 2)
            if dipping:
                px, py = p['left'] - 2, p['top'] + 7 + (i % 2)
                c.line(p['left'] + 8, py + 1, px + 1, py, 'T'), c.px(px, py, ch), c.px(px, py + 1, ch)
                c.rect(p['left'] + 7, py, 5, 3, 's'), c.rect(p['left'] + 7, py, 4, 2, 'B')
            else: brush(c, p, *tip, ch)
    for at in (2, 3):                                      # steps back, a thumb up to measure
        s = Strip(f'paint_{name}_look_{at - 1}', W, H, AX, 8, False, 'he steps back, one eye shut behind his thumb, thinks, and nods')
        for i in range(28):
            c = s.new()
            easel(c, name, marks[at])
            thumb = 3 <= i < 16
            if i < 3: kw = dict(look=(1, 0), ra='low')
            elif thumb: kw = dict(eyes='wink', look=(1, 0), ra=(0, 1, 5, 3), sx=-1 if i % 8 < 4 else 0)
            elif i < 23: kw = dict(eyes='half' if i % 6 < 4 else 'open', look=(0, -1), mouth='line', ra=(0, 6, 2, 3), sx=-1)
            else: kw = dict(eyes='happy', mouth='smile', ra='low', dy=1 if i % 2 else 0)
            p = painter(c, **kw)
            if thumb: c.rect(p['left'] + 18, p['top'] - 2, 2, 3, 'B')
            if 16 <= i < 22: c.put(['.ww.', 'w..w', '..w.', '.w..', '....', '.w..'] if at == 2 else ['.w.', '.w.', '.w.', '...', '.w.'], p['left'] + 5, p['top'] - 12)
    s = Strip(f'paint_{name}_done', W, H, AX, 10, False, 'ta-da: the painting shines, he loves it; then the canvas is swapped for a blank one')
    for i in range(46):
        c = s.new()
        if i < 36: easel(c, name, total)
        else: easel(c, None, y=0, board=i >= 39)
        if i < 30:
            for k in range(3):
                t = (i + k * 4) % 12
                if t < 6: spark(c, BX + [0, 17, 9][k], BY + [1, 10, -2][k], [0, 1, 2, 2, 1, 0][t], 'q')
        hop = [0, 3, 5, 5, 3, 0, 0, 0][i % 8] if 4 <= i < 28 else 0
        p = painter(c, hat=1 if hop == 5 else 0, palette=not 4 <= i < 30, eyes='shine' if i < 4 else 'star' if i < 14 else 'happy' if i < 34 else 'open', look=(1, 0), mouth='D' if 4 <= i < 30 else 'smile' if i < 36 else None,
                    dy=hop, la='high' if 4 <= i < 28 else 'low', ra='high' if 4 <= i < 28 else 'low')
        if 12 <= i < 30: heart(c, AX + 11, max(0, 8 - (i - 12) // 2), big=i > 14)
        poof(c, BX + 9, BY + 6, 16, 12, i - 35)

s = Strip('paint_out', W, H, AX, 10, False, 'he bows, the easel, the palette and the beret go')
for i in range(26):
    c = s.new()
    bow = 2 <= i < 9
    if i < 12:
        easel(c, None)
        painter(c, eyes='calm' if bow else 'happy', mouth='smile' if not bow else None, la=(0, 5, 3, 3), ra='low' if not bow else (0, 6, 5, 3), flat=2 if bow and i not in (2, 8) else 1 if bow else 0, hat=-1 if 3 <= i < 8 else 0)
    else:
        k = i - 12
        p = clawd(c, AX, H, body='B', eyes='happy' if k < 8 else 'open')
        if k < 3: c.put(BERET, p['left'] + 1, p['top'] - 4)
        poof(c, BX + 9, 16, 20, 20, k), poof(c, AX, p['top'] - 2, 14, 5, k - 2), poof(c, p['left'] - 2, p['top'] + 8, 7, 5, k)
