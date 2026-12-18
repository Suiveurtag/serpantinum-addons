"""Christmas (Clawd.christmas): he decorates a fir taller than him, baubles of three colours, a garland, the star on top (on a big hop),
then sits and admires it lit up. He steps in front of it to reach in, and back."""
from .kit import Strip, clawd, heart, poof, spark

W, H, AX = 52, 42, 12
TX = 36                                                   # the fir's middle

FIR = ['...........E...........',
       '..........eEe..........',
       '.........eeeEe.........',
       '........eeeeeEe........',
       '.......eeeeeeeEe.......',
       '......EEEeeeeeEEE......',
       '........eeeeeEe........',
       '.......eeeeeeeEe.......',
       '......eeeeeeeeeEe......',
       '.....eeeeeeeeeeeEe.....',
       '....eeeeeeeeeeeeeEe....',
       '...EEEEeeeeeeeeeEEEE...',
       '......eeeeeeeeeEe......',
       '.....eeeeeeeeeeeEe.....',
       '....eeeeeeeeeeeeeEe....',
       '...eeeeeeeeeeeeeeeEe...',
       '..eeeeeeeeeeeeeeeeeEe..',
       '.EEEEEeeeeeeeeeeeEEEEE.',
       '....eeeeeeeeeeeeeEe....',
       '...eeeeeeeeeeeeeeeEe...',
       '..eeeeeeeeeeeeeeeeeEe..',
       '.eeeeeeeeeeeeeeeeeeeEe.',
       'eeeeeeeeeeeeeeeeeeeeeEe',
       'EEEEEEEEeeeeeeeEEEEEEEE',
       '..........TTt..........',
       '..........TTt..........',
       '........RRRRRRR........',
       '........RrrrrrR........',
       '........RrrrrrR........',
       '.........RRRRR.........']
FX, FY = TX - 11, H - len(FIR)                            # its top left corner
TOP = (TX, FY - 1)                                        # where the star sits
# the baubles, by colour, in the order he hangs them (canvas cells)
BAUBLES = {'r': [(FX + 5, FY + 21), (FX + 9, FY + 14), (FX + 13, FY + 8)],
           'q': [(FX + 9, FY + 19), (FX + 14, FY + 15), (FX + 11, FY + 3)],
           'b': [(FX + 15, FY + 20), (FX + 6, FY + 16), (FX + 15, FY + 10)]}
SHINE = {'r': 'h', 'q': 'W', 'b': 'y'}
GARLAND = [(FX + 3 + k, FY + 22 - (k * 16) // 17 + (1 if k % 4 in (1, 2) else 0)) for k in range(17)]
STAR = ['..q..', '.qFq.', 'qqFqq', '.q.q.']
REST = H - 16                                             # his head's top, standing


def ball(c, x, y, colour):
    c.rect(x, y, 2, 2, 'Q' if colour == 'q' else colour.upper())
    c.px(x, y, colour)


def fir(c, hung=(), garland=0, star=False, lit=-1):
    """The fir and what is on it so far: hung = [(colour, index)...], garland = how many of its beads, star; lit = the twinkle's clock."""
    c.put(FIR, FX, FY)
    for k, (x, y) in enumerate(GARLAND[:garland]):
        c.px(x, y, 'F' if lit >= 0 and (k + lit) % 4 == 0 else 'q')
    for colour, i in hung:
        x, y = BAUBLES[colour][i]
        ball(c, x, y, colour)
        c.px(x + 1, y - 1, 'g')                           # its hook
        if lit >= 0 and (lit + i * 3 + 'rqb'.index(colour) * 2) % 6 == 0:
            c.px(x, y, SHINE[colour])
    if star:
        c.put(STAR, TOP[0] - 2, TOP[1] - 3)
        if lit >= 0 and lit % 8 < 3:
            spark(c, TOP[0], TOP[1] - 2, 1 + lit % 8, 'F', 'W')


def everything(colours='rqb'):
    return [(c, i) for c in colours for i in range(3)]


def reach(bx, by):
    """Where he stands to put something at (bx, by) with his right paw (a 3x3 block beside him): his middle, how high he hops, the arm."""
    hop = max(0, min(12, REST + 1 - by))
    top = REST - hop
    return bx - 11, hop, (0, max(-4, min(8, by - top - 1)), 3, 3)


def walk(c, frm, to, k, n, **kw):
    """Frame k of n walking from his middle at frm to to."""
    x = round(frm + (to - frm) * k / n)
    return clawd(c, x, H, legs='walkA' if k % 2 else 'walkB' if k < n else 'stand', **kw), x


s = Strip('tree_in', W, H, AX, 10, False, 'Christmas: a fir taller than him appears in a puff; wide eyes, then he claps')
for i in range(28):
    c = s.new()
    if i >= 6: fir(c)
    poof(c, TX, H - 15, 24, 30, i - 4)
    if i < 4: clawd(c, AX, H, eyes='open', look=(1, 0) if i > 1 else (0, 0))
    elif i < 12: clawd(c, AX, H, eyes='wide', look=(1, -1), mouth='o' if i >= 6 else None)
    else:
        k = i - 12
        clap = k % 4 < 2 and k < 12
        p = clawd(c, AX, H, eyes='happy', mouth='D' if k < 12 else 'smile', la=(-2, 4, 3, 3) if clap else 'out', ra=(-2, 4, 3, 3) if clap else 'out')
        if k in (1, 5, 9): spark(c, AX, p['top'] - 3, 1, 'q')


def hang(strip, colour):
    """Three baubles of a colour: he walks up in front of the fir, hangs each (the high one on a hop), then walks back."""
    done = everything('rqb'[:'rqb'.index(colour)])
    spots = BAUBLES[colour]
    here = AX
    for n, (bx, by) in enumerate(spots):
        ax, hop, arm = reach(bx, by)
        for k in range(5):                                # to the spot, the bauble in his paw
            c = strip.new()
            fir(c, done + [(colour, m) for m in range(n)])
            p, _ = walk(c, here, ax, k + 1, 5, eyes='open', look=(1, -1 if by < REST + 3 else 0), ra='mid', la='out')
            ball(c, p['rh'][0] + 1, p['rh'][1] - 1, colour)
        here = ax
        for k in range(9):                                # up, on, a glint, pleased
            c = strip.new()
            on = k >= 5
            fir(c, done + [(colour, m) for m in range(n + on)])
            up = [0, .5, 1, 1, 1, .6, .3, 0, 0][k]
            p = clawd(c, ax, H, eyes='open' if k < 5 else 'happy', look=(1, -1 if by < REST + 3 else 0), ra=arm if 1 <= k <= 5 else 'mid', la='out',
                      dy=round(hop * up), mouth='o' if k in (3, 4) else None)
            if not on: ball(c, p['rh'][0] + 1, p['rh'][1] - 1, colour)
            if k in (5, 6): spark(c, bx + 1, by - 1 if k == 6 else by, 1 if k == 5 else 2, 'q' if colour != 'q' else 'F', 'W')
    for k in range(8):                                    # back to his place
        c = strip.new()
        fir(c, done + [(colour, m) for m in range(3)])
        walk(c, here, AX, k + 1, 8, eyes='happy' if k > 5 else 'open', look=(1, 0) if k > 5 else (-1, 0))


for colour, about in (('r', 'red'), ('q', 'gold'), ('b', 'blue')):
    s = Strip(f'tree_hang_{"rqb".index(colour) + 1}', W, H, AX, 10, False, f'three {about} baubles, the high one on a hop')
    hang(s, colour)

s = Strip('tree_garland', W, H, AX, 10, False, 'a gold garland drawn bead by bead across the fir, from the bottom up, then back')
first = reach(*GARLAND[0])[0]
for i in range(48):
    c = s.new()
    if i < 6:
        beads = 0
        fir(c, everything())
        p, _ = walk(c, AX, first, i + 1, 6, eyes='open', look=(1, 0), ra='mid', la='out')
        c.put(['.qq.', 'q..q', '.qq.'], p['rh'][0] - 1, p['rh'][1] - 1)     # coiled in his paw
    elif i < 40:
        beads = min(len(GARLAND), (i - 6) * len(GARLAND) // 30 + 1)
        fir(c, everything(), garland=beads)
        bx, by = GARLAND[beads - 1]
        ax, hop, arm = reach(bx, by)
        p = clawd(c, ax, H, eyes='open', look=(1, -1 if by < REST + 3 else 0), ra=arm, la='out', dy=hop, legs='walkA' if i % 4 < 2 and not hop else 'stand')
        c.line(p['rh'][0] + 1, p['rh'][1], bx, by, 'q')
        last = ax
    else:
        fir(c, everything(), garland=len(GARLAND))
        walk(c, last, AX, i - 39, 8, eyes='happy' if i > 44 else 'open', look=(1, 0) if i > 44 else (-1, 0))

s = Strip('tree_star', W, H, AX, 10, False, 'the star: he holds it up and hops, too short twice; the third hop, the highest, sets it on top; it shines')
for i in range(52):
    c = s.new()
    placed = i >= 39
    fir(c, everything(), garland=len(GARLAND), star=placed, lit=(i - 39) if placed else -1)
    if i < 6:                                             # in front of the fir's middle
        p, _ = walk(c, AX, TX - 2, i + 1, 6, eyes='open', look=(1, -1), la='high', ra='high')
    elif i < 39:
        k = (i - 6) % 11
        jump = (i - 6) // 11
        peak = [5, 7, 14][jump]
        hop = round(peak * [0, .4, .75, .95, 1, .95, .75, .4, 0, 0, 0][k])
        p = clawd(c, TX - 2, H, eyes='shut' if hop and jump < 2 else 'open', look=(0, -1), la='high', ra='high', dy=hop,
                  crouch=1 if k in (9, 10) else 0, mouth='o' if jump == 2 and hop > 10 else None)
    else:
        k = i - 39
        if k < 8: p = clawd(c, TX - 2, H, eyes='star', look=(0, -1), la='up', ra='up', mouth='D')
        else: p, _ = walk(c, TX - 2, AX, k - 7, 5, eyes='happy', look=(-1, 0))
    if not placed:                                        # the star, between his paws, above his hat
        c.put(STAR, (p['lh'][0] + p['rh'][0]) // 2 - 2, p['top'] - 11)
        c.rect(p['lh'][0], p['top'] - 8, 2, 4, '#'), c.rect(p['rh'][0] - 1, p['top'] - 8, 2, 4, '#')   # his paws reach up to it
    if 39 <= i < 45: spark(c, TOP[0], TOP[1] - 2, min(3, i - 38), 'F', 'W')

s = Strip('tree_admire', W, H, AX, 6, True, 'the fir lit up, baubles and garland twinkling, the star glinting; he sits and gazes, a heart now and then')
for i in range(24):
    c = s.new()
    fir(c, everything(), garland=len(GARLAND), star=True, lit=i)
    p = clawd(c, AX, H, eyes='calm' if i % 12 < 9 else 'happy', look=(1, -1), legs='sit', la='low', ra='low')
    if 6 <= i < 14: heart(c, AX + 4, p['top'] - 4 - (i - 6) // 2, big=i >= 9)

s = Strip('tree_out', W, H, AX, 10, False, 'a last look, a wave goodbye, and the fir goes in a puff')
for i in range(26):
    c = s.new()
    if i < 12: fir(c, everything(), garland=len(GARLAND), star=True, lit=i)
    poof(c, TX, H - 15, 24, 32, i - 10)
    if i < 12: clawd(c, AX, H, eyes='happy', look=(1, 0), ra=(0, -2 - (i % 4 < 2), 3, 6), la='out', mouth='smile')
    else: clawd(c, AX, H, eyes='open' if i < 22 else 'happy' if i < 25 else 'open', look=(1, 0) if i < 20 else (0, 0))
