"""Cooking: a toque, three vegetables tossed into the pot, the soup stirred, tasted, salted, then eaten."""
import math

from .kit import Strip, clawd, heart, poof, puff, spark

W, H, AX = 46, 31, 21
TOQUE = '''
...wwwww.wwww...
.wwwwwwwwwwwwww.
wwwwwwwwwwwwwwww
wwwwwwwwwwwwwwww
.wwwlwwwwwlwwww.
..wwlwwwwwlwww..
..wwwwwwwwwwww..
..llllllllllll..'''
POT = '''
.llllllllll.
.ffffffffff.
RrrrrrrrrrrR
.rWrrrrrrrR.
.rWrrrrrrrR.
..RRRRRRRR..'''
BOWL = '''
wwwwwwwwwwww
.bybbbbbbbn.
.bbbbbbbbbn.
...nnnnnn...'''
VEG = {  # body, cut face, leaves
    'carrot': ('f', 'F', 'e'), 'leek': ('w', 'e', 'E'), 'beet': ('P', 'h', 'e')}


def counter(c, y=0):
    c.rect(3, 22 + y, 40, 1, 'U')
    c.rect(3, 23 + y, 40, 1, 'u')
    c.rect(4, 24 + y, 38, 1, 'T')
    c.rect(4, 25 + y, 38, 5, 'w')
    for x in (4, 16, 28, 41):
        c.rect(x, 25 + y, 1, 5, 'l')
    c.px(14, 27 + y, 'Q'), c.px(18, 27 + y, 'Q')
    c.rect(5, 30 + y, 36, 1, 't')
    c.rect(30, 25 + y, 10, 5, 'G')         # the oven
    c.rect(31, 27 + y, 8, 2, 'k')


def stove(c, t, soup=True, lit=True, y=0):
    if lit:
        for i in range(8):
            c.px(31 + i, 21 + y, 'bybnybyb'[(i + t) % 8])
        c.rect(32 + t % 3, 27 + y, 3, 1, 'f')
        c.rect(34 - t % 2, 28 + y, 4, 1, 'R')
    c.put(POT, 29, 15 + y, swap={} if soup else {'f': 'k'})
    if soup:
        for k in range(2):
            c.px(31 + (t * 3 + k * 5) % 8, 16 + y, 'F')


def steam(c, x, y, t, n=3):
    """n wavy wisps rising from (x, y); t loops every 8."""
    for k in range(n):
        p = (t / 8 + k / n) % 1
        bx, by = x + (k - (n - 1) / 2) * 4, y - p * 8
        length = 4 if p < .6 else 3 if p < .8 else 1
        for j in range(length):
            yy = by - j
            c.px(bx + round(math.sin(yy * .95 + k * 2) * 1.1), yy, 'W' if p < .5 else 'w' if p < .8 else 'l')


def chef(c, hat=0, **kw):
    p = clawd(c, AX, 27, body='B', **{'legs': 'stand', **kw})
    c.put(TOQUE, p['left'], p['top'] - 7 - hat)
    return p


# --- he puts the toque on, the counter drops in, the pot lands on its burner
s = Strip('cook_in', W, H, AX, 12, False, 'the toque drops onto his head, the kitchen counter lands in front of him, the pot on its burner')
for i in range(24):
    c = s.new()
    up = 0 if i < 12 else 4                                # on a stool behind the counter
    hop = {10: 2, 11: 4, 12: 4, 13: 2}.get(i, 0)
    eyes, look = ('open', (0, 0)) if i < 2 else ('open', (0, -1)) if i < 5 else ('squeeze', (0, 0)) if i == 5 else ('happy', (0, 0)) if i < 9 else ('open', (0, 0)) if i < 16 else ('open', (1, 0)) if i < 21 else ('happy', (0, 0))
    arms = 'up' if i in (10, 11, 12, 13) else 'out'
    p = clawd(c, AX, 31, eyes=eyes, look=look, body='B', dy=up + hop if i >= 12 else hop, flat=1 if i in (5, 14) else 0, la=arms, ra=arms)
    if i >= 2:
        drop = [17, 9, 3, 0, -1, 0][min(5, i - 2)]
        c.put(TOQUE, p['left'], p['top'] - 7 - drop)
    if i >= 11:
        y = [-26, -14, -4, 0][min(3, i - 11)]
        counter(c, y)
        if i in (14, 15, 16):
            for x in (1, 44):
                puff(c, x + (-1 if x < 9 else 1) * (i - 14), 29 - (i - 14), [2, 1, 0][i - 14])
    if i >= 17:
        y = [-16, -8, 0, -1, 0][min(4, i - 17)]
        stove(c, i, lit=i >= 21, y=y)
        if i >= 19: c.rect(4, 21, 12, 1, 'u')

# --- chopping a vegetable, then tossing the slices over his head into the pot
def chop(name, veg):
    flesh, face, leaf = VEG[veg]
    s = Strip(name, W, H, AX, 10, False, f'he chops a {veg} on the board, then tosses the slices over his toque into the pot')
    for i in range(32):
        c = s.new()
        cuts = max(0, min(9, (i - 3) // 2 + 1)) if i >= 3 else 0
        cutting = 3 <= i < 21
        down = cutting and (i - 3) % 2 == 1
        tossing = i >= 23
        eyes, look, arm = 'open', (-1, 1), 'out'
        if i < 2: arm = (0, 2, 4, 3)
        elif cutting: arm = (0, 2 if down else -1, 3, 3)
        elif i in (21, 22): eyes, arm = 'angry', (0, 5, 4, 3)
        elif tossing:
            k = i - 23
            arm = 'high' if k < 4 else 'up' if k < 6 else 'out'
            eyes, look = ('wide', (0, -1)) if k < 3 else ('wide', (1, -1)) if k < 5 else ('happy', (0, 0))
        p = chef(c, hat=1 if down or i == 23 else 0, eyes=eyes, look=look, la=arm, ra='low' if cutting else 'out', dy=1 if i in (23, 24) else 0, crouch=1 if i in (21, 22) else 0)
        counter(c)
        stove(c, i)
        steam(c, 35, 13, i, 2)
        c.rect(4, 21, 12, 1, 'u')
        if i < 23:                                          # the vegetable, sliced from the right
            y = 19 if i > 0 else 16
            for k in range(9):
                cut = k >= 9 - cuts
                for r in range(2):
                    c.px(5 + k, y + r, face if cut and k % 2 else flesh)
            if cuts < 9:
                c.put([leaf + '.', leaf + leaf], 4, y - 1)
        if cutting:                                         # the cleaver follows the cut
            x = 13 - min(8, cuts)
            hx, hy = p['lh']
            c.rect(min(hx, x), hy - 1, max(3, 13 - min(hx, x)), 3, 'B')
            c.rect(x, hy + 2, 2, 1, 'k')
            c.rect(x - 1, hy + 3, 4, 3 if down else 4, 'l')
            c.rect(x - 1, hy + (5 if down else 6), 4, 1, 'W')
        if tossing:
            for k in range(7):
                q = (i - 23 - k * .35) / 5
                if 0 <= q <= 1:
                    x, y = 8 + k * .7 + q * 26, 18 - math.sin(q * math.pi) * 17 - q * 2
                    c.put([flesh + face] if k % 2 else [face, flesh], round(x), round(y))
            if i in (28, 29, 30):
                for dx, dy in ((-4, -2), (-1, -4), (2, -3), (5, -1)):
                    c.px(35 + dx, 15 + dy + (i - 29), flesh if dx % 2 else 'F')
chop('cook_chop_1', 'carrot')
chop('cook_chop_2', 'leek')
chop('cook_chop_3', 'beet')

# --- the soup simmers, the spoon goes round
def stirring(c, t, eyes='open', look=(1, 1)):
    k = [0, 2, 4, 5, 4, 2, 0, -1][t % 8]
    sway = [0, 0, 1, 1, 1, 0, 0, 0][t % 8]
    p = chef(c, hat=1 if t % 8 in (2, 6) else 0, eyes=eyes, look=look, la='low', ra=(0, -1, 4 + k, 3), sx=sway)
    counter(c)
    c.line(p['left'] + 16 + 2 + k, p['top'] - 5, p['left'] + 16 + 2 + k, 17, 'T')
    stove(c, t)
    c.rect(p['left'] + 16, p['top'] - 1, 4 + k, 3, 'B')
    c.rect(4, 21, 12, 1, 'u')
    return p
s = Strip('cook_stir', W, H, AX, 8, True, 'he stirs the soup, steam rolling up, the burner flickering')
for i in range(16):
    c = s.new()
    stirring(c, i, eyes='shut' if i == 11 else 'open')
    steam(c, 35, 13, i, 3)

# --- tasting: blows on the spoon, tries it, stars in his eyes
s = Strip('cook_taste', W, H, AX, 8, False, 'he lifts the spoon, blows on it, tastes, thinks it over, then stars in his eyes')
for i in range(26):
    c = s.new()
    if i < 2:
        stirring(c, i, look=(1, 1)); steam(c, 35, 13, i, 2); continue
    at = i - 2
    eyes, look, mouth, hat = 'open', (1, 0), None, 0
    if 3 <= at < 8: mouth, eyes, look = 'o', 'half', (1, 0)            # blowing
    elif 8 <= at < 10: mouth, eyes, look = 'O', 'open', (1, 0)
    elif 10 <= at < 16: mouth, eyes = ('chewA' if at % 2 else 'chewB'), 'calm'
    elif at == 16: eyes, look = 'open', (0, 0)
    elif 17 <= at < 22: eyes, mouth, hat = 'star', 'smile', [2, 1, 0, 0, 0][at - 17]
    elif at >= 22: eyes, mouth = 'happy', 'smile'
    eating = 10 <= at < 14
    p = chef(c, hat=hat, eyes=eyes, look=look, mouth=mouth, la='up' if 17 <= at < 22 else 'low', ra=(0, 2, 3, 4), dy=1 if at in (17, 18) else 0)
    counter(c); stove(c, i); steam(c, 35, 13, i, 2)
    c.rect(4, 21, 12, 1, 'u')
    x, y = p['left'] + 17, p['top'] + 4
    if eating:                                              # the spoon is in his mouth
        c.line(x, y - 1, p['left'] + 9, p['top'] + 6, 'T'); c.rect(p['left'] + 16, p['top'] + 2, 3, 4, 'B')
    else:
        full = at < 10
        tip = (p['left'] + 13, p['top'] + 4) if 8 <= at < 10 else (x - 1 + (2 if at < 2 else 0), y - 5)
        c.line(x, y + 1, tip[0] + 1, tip[1] + 1, 'T')
        c.rect(tip[0] - 1, tip[1], 4, 2, 'T')
        if full: c.rect(tip[0], tip[1], 2, 1, 'f')
        c.rect(p['left'] + 16, p['top'] + 2, 3, 4, 'B')
        if 3 <= at < 8:                                     # little breaths over the spoon
            for k in range(2): puff(c, p['left'] + 11 + ((at + k * 2) % 4) * 3, p['top'] + 4 - k * 3 - (at % 2), k % 2, 'W', None)
        elif at < 3: puff(c, tip[0], tip[1] - 3, 0, 'W', None)
    if 17 <= at < 22:
        spark(c, 8, 10 - (at - 17), 1 + (at % 2)); spark(c, 33, 7 + (at - 17) % 3, 1)

# --- a pinch of salt, with style
s = Strip('cook_salt', W, H, AX, 10, False, 'he shakes the salt over the pot, swaying to it')
for i in range(22):
    c = s.new()
    if i < 1:
        stirring(c, 0); steam(c, 35, 13, 0, 2); continue
    shake = i % 2
    inout = [(-3, 4), (-1, 7)][i - 1] if i < 3 else (-3, 4) if i > 19 else ((-4 if shake else -2), 8)
    p = chef(c, hat=shake, eyes='happy' if 3 <= i < 20 else 'open', look=(1, 0), la='up' if 3 <= i < 20 and (i // 4) % 2 else 'low', ra=(0, inout[0], inout[1], 3), sx=(1 if (i // 2) % 2 else -1) if 3 <= i < 20 else 0)
    counter(c); stove(c, i); steam(c, 35, 13, i, 2)
    c.rect(4, 21, 12, 1, 'u')
    hx, hy = p['rh']
    c.rect(hx - 2, hy + 1, 3, 3, 'W'); c.rect(hx - 2, hy + 4, 3, 1, 'g')
    c.rect(hx - 3, hy - 1, 4, 3, 'B')
    if 4 <= i < 20:
        for k in range(4):
            c.px(hx - 2 + (k * 2 + i) % 4, hy + 5 + (i * 2 + k * 3) % 5, 'W')

# --- dishing up
def bowl(c, x=15, y=18, full=True, t=0):
    c.put(BOWL, x, y)
    if full: c.rect(x + 1, y, 10, 1, 'f'); c.px(x + 2 + t % 8, y, 'F')
s = Strip('cook_serve', W, H, AX, 10, False, 'the board goes, a bowl slides in, two ladles of soup go from the pot to the bowl')
for i in range(26):
    c = s.new()
    cyc = (i - 6) % 9 if 6 <= i < 24 else -1
    path = [(8, -1), (8, 0), (6, -3), (3, -4), (0, -3), (-2, -1), (-2, -1), (1, -4), (6, -3)]
    reach, oy = path[cyc] if cyc >= 0 else (4, -1)
    level = 0 if i < 11 else 1 if i < 20 else 2
    over = cyc in (4, 5, 6)
    p = chef(c, eyes='open' if i != 13 else 'shut', look=(1, 1) if not over else (0, 1), la='low', ra=(0, oy, max(3, 4 + reach), 3) if not over else (0, 0, 3, 3), hat=1 if cyc == 3 else 0)
    counter(c); stove(c, i, lit=i < 24)
    steam(c, 35, 13, i, 2)
    if i < 4: c.rect(4, 21, 12, 1, 'u')
    if 2 <= i < 7: poof(c, 10, 20, 10, 5, i - 2)
    if i >= 4:
        bx = [2, 9, 14, 15][min(3, i - 4)]
        bowl(c, bx, 18, level > 0, i)
    if cyc >= 0:
        hx, hy = p['rh']
        tip = (25, 14) if over else (hx, 14 if cyc < 2 else hy + 4)
        if over:
            c.line(hx, hy, 24, 13, 'g'); c.rect(21, 13, 4, 2, 'g'); c.rect(21, 13, 4, 1, 'f' if cyc < 5 else 'g')
            if cyc >= 5: c.rect(22, 15, 2, 2, 'f')
        else:
            c.line(hx, hy, hx, hy + 4, 'g')
            if cyc >= 2: c.rect(hx - 2, hy + 4, 4, 2, 'g'); c.rect(hx - 2, hy + 4, 4, 1, 'f' if cyc < 7 else 'g')
        c.rect(p['left'] + 16, p['top'] + (0 if over else oy), max(3, 4 + reach) if not over else 3, 3, 'B')

# --- eating, a spoonful at a time
s = Strip('cook_eat', W, H, AX, 8, False, 'a spoonful of soup: dips, opens wide, chews with his eyes shut')
for i in range(14):
    c = s.new()
    dip, up, mouthful, chew = i in (1, 2), i in (3, 4), i in (5, 6), 7 <= i < 12
    eyes, look, mouth = 'open', (0, 1), None
    if up: mouth = 'o'
    if mouthful: mouth, look = 'O', (0, 0)
    if chew: eyes, mouth = 'calm', 'chewA' if i % 2 else 'chewB'
    if i >= 12: eyes = 'happy'
    p = chef(c, eyes=eyes, look=look, mouth=mouth, la='low', ra=(0, 5, 3, 4) if not (up or mouthful) else (0, 3, 3, 4), hat=1 if i in (7, 9) else 0)
    counter(c); stove(c, i, lit=False); bowl(c, t=i)
    steam(c, 12, 17, i, 1); steam(c, 30, 14, i + 4, 1)
    x, y = p['left'] + 17, p['top'] + (4 if up or mouthful else 7)
    if dip: c.line(x, y, 24, 17, 'W')
    elif up: c.line(x, y, 26, 16, 'W'); c.rect(23, 15, 3, 2, 'W'); c.rect(23, 15, 3, 1, 'f')
    elif mouthful: c.line(x, y, 23, 17, 'W')
    else: c.line(x + 1, y, x + 1, y - 3, 'l'); c.rect(x, y - 5, 2, 2, 'W')
    c.rect(p['left'] + 16, p['top'] + (3 if up or mouthful else 5), 3, 4, 'B')

# --- finishing: drinks the rest, a happy sigh, everything goes
s = Strip('cook_end', W, H, AX, 10, False, 'he drinks the rest from the bowl, sighs with a heart, the kitchen and the toque go')
for i in range(36):
    c = s.new()
    if i < 22:
        drink = 4 <= i < 13
        tilt = 5 <= i < 12
        eyes, mouth = ('open', None) if i < 4 else ('happy', 'smile') if i >= 14 else ('calm', None)
        p = chef(c, eyes=eyes, look=(0, 1), mouth=mouth, la=(0, 3, 2, 4) if drink else 'low' if i < 14 else (0, 7, 2, 3), ra=(0, 3, 2, 4) if drink else 'low' if i < 14 else (0, 7, 2, 3))
        counter(c); stove(c, i, lit=False)
        by = 18 if i < 2 else [16, 14][min(1, i - 2)] if i < 4 else 14 - (1 if tilt and i % 2 else 0) if drink else [16, 18][min(1, i - 13)]
        bowl(c, 15, by, full=i < 4, t=i)
        if drink: c.rect(p['left'] - 2, p['top'] + 3, 3, 4, 'B'); c.rect(p['left'] + 15, p['top'] + 3, 3, 4, 'B')
        if i >= 14:
            heart(c, 31, 11 - (i - 14) // 2, big=i > 15)
            if i < 19: puff(c, 25 + (i - 14), 16 - (i - 14) // 2, 1 if i < 17 else 0, 'W', None)
    else:
        k = i - 22
        fall = [4, 6, 5, 2, 0][k - 2] if 2 <= k < 7 else 4 if k < 2 else 0    # off the stool
        p = clawd(c, AX, 31, eyes='happy' if k < 9 else 'open', body='B', dy=fall, flat=1 if k == 7 else 0, la='up' if 2 <= k < 7 else 'out', ra='up' if 2 <= k < 7 else 'out')
        if k < 6: c.put(TOQUE, p['left'], p['top'] - 7 - (1 if k == 4 else 0))
        if k < 1: counter(c); stove(c, i, lit=False); bowl(c, 15, 18, False)
        poof(c, 23, 24, 38, 12, k)
        poof(c, 21, p['top'] - 4, 14, 8, k - 5)
