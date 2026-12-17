"""A video game on an old television: the level, the boss, game over, then victory."""
import math

from .kit import Strip, clawd, poof, puff

W, H, AX = 50, 26, 12
TX, TY = 29, 6       # the television's corner
SX, SY, SW, SH = TX + 2, TY + 2, 13, 10      # its screen

TV = '''
TTTTTTTTTTTTTTTTTTTT
TuuuuuuuuuuuuuuuuuuT
TukkkkkkkkkkkkkuuggT
TukkkkkkkkkkkkkuukkT
TukkkkkkkkkkkkkuukkT
TukkkkkkkkkkkkkuuggT
TukkkkkkkkkkkkkuuqqT
TukkkkkkkkkkkkkuuggT
TukkkkkkkkkkkkkuuggT
TukkkkkkkkkkkkkuuggT
TukkkkkkkkkkkkkuuggT
TukkkkkkkkkkkkkuuggT
TuuuuuuuuuuuuuuuuuuT
TTTTTTTTTTTTTTTTTTTT'''


def tv(c, screen=None, y=0, on=True):
    """The set on its little cabinet, with the console; screen(put) draws the 13x10 picture."""
    ax = TX + 9
    c.line(ax, TY + y - 1, ax - 5, TY + y - 5, 'g'), c.line(ax, TY + y - 1, ax + 4, TY + y - 5, 'g')
    c.rect(ax - 1, TY + y - 1, 3, 1, 'G')
    c.put(TV, TX, TY + y)
    c.rect(SX, SY + y, SW, SH, 'N' if on else 'k')
    if screen:
        def put(x, yy, w, h, ch):
            for j in range(h):
                for i in range(w):
                    if 0 <= x + i < SW and 0 <= yy + j < SH:
                        c.px(SX + x + i, SY + y + yy + j, ch)
        screen(put)
    elif not on:
        c.px(SX + 2, SY + y + 1, 'g'), c.px(SX + 1, SY + y + 2, 'g')
    c.rect(TX + 1, TY + y + 14, 18, 1, 't')
    c.rect(TX + 1, TY + y + 15, 18, 5, 'T')
    c.rect(TX + 1, TY + y + 19, 18, 1, 't')
    c.rect(TX + 3, TY + y + 16, 12, 2, 'l'), c.rect(TX + 3, TY + y + 18, 12, 1, 'g')      # the console
    c.px(TX + 4, TY + y + 17, 'r' if on else 'G')


def hero(put, x, y):
    """Himself, three pixels wide, in the game."""
    put(x, y, 3, 2, 'B'), put(x, y + 2, 1, 1, 'B'), put(x + 2, y + 2, 1, 1, 'B'), put(x + 2, y, 1, 1, 'o')


def runner(i):
    """The level scrolls one pixel a frame; he hops over a spike, then over a block, picking coins."""
    def draw(put):
        for k, (sx, sy) in enumerate(((2, 1), (7, 0), (11, 2), (5, 3))):
            put((sx - i // 4) % 13, sy, 1, 1, 'b' if (i + k * 5) % 12 < 9 else 'W')
        put(0, 9, 13, 1, 'e')
        for x in range(13): put(x, 9, 1, 1, 'E' if (x + i) % 4 == 0 else 'e')
        for start, kind in ((10, 0), (22, 1)):
            x = (start - i) % 24 - 4
            if kind == 0: put(x + 1, 7, 1, 1, 'r'), put(x, 8, 3, 1, 'r')
            else: put(x, 7, 2, 2, 'g'), put(x, 7, 2, 1, 'l')
            if x > 1: put(x + (1 if kind == 0 else 0), 3, 1, 1, 'q'), put(x + (1 if kind == 0 else 0), 4, 1, 1, 'F')
        h = 0
        for start in (10, 22):
            x = (start - i) % 24 - 4
            if -2 <= x <= 5: h = max(h, [1, 3, 4, 5, 5, 4, 3, 1][x + 2])
        hero(put, 1, 6 - h)
    return draw


def boss(i):
    """The boss: a purple blob, its shots, his shots."""
    def draw(put):
        for k, (sx, sy) in enumerate(((1, 1), (5, 2), (9, 0))): put((sx - i) % 13, sy, 1, 1, 'b')
        put(0, 9, 13, 1, 'R')
        by = 2 + round(math.sin(i / 8 * 6.283) * 1.4)
        hit = i % 8 in (3, 4)
        put(8, by, 5, 6, 'H' if hit else 'p'), put(7, by + 1, 1, 4, 'P'), put(9, by + 1, 1, 2, 'W'), put(11, by + 1, 1, 2, 'W'), put(9, by + 4, 3, 1, 'P')
        hy = 6 - [0, 2, 3, 3, 2, 0, 0, 0][i % 8]
        hero(put, 1, hy)
        for k in range(2):
            put((4 + i * 2 + k * 4) % 8 + 4, hy + 1, 2, 1, 'y')
            put(7 - (i + k * 4) % 8, 4 + k * 2, 1, 1, 'h')
        put(0, 0, 13, 1, 'G'), put(0, 0, 9 - i // 8, 1, 'r')
    return draw


def picture(bg, rows=()):
    """A still image on a plain colour."""
    def draw(put):
        put(0, 0, SW, SH, bg)
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != '.': put(i, j, 1, 1, ch)
    return draw
LOST = ['.............', '.............', '..r.r...r.r..', '...r.....r...', '..r.r...r.r..', '.............', '....rrrrr....', '...r.....r...', '.............', '.............']
STAR = ['......q......', '.....qqq.....', '.....qFq.....', '.qqqqqFqqqqq.', '..qqqFFFqqq..', '...qqFFFqq...', '...qqqFqqq...', '..qqqq.qqqq..', '..qq.....qq..', '.............']


def pad(c, p, y, tilt=0):
    """The controller over his belly, both hands on it."""
    x = p['left'] + 3
    c.rect(x, y, 10, 3, 'l'), c.rect(x + 1, y + 3, 2, 1, 'l'), c.rect(x + 7, y + 3, 2, 1, 'l')
    c.rect(x + 2, y, 1, 3, 'k'), c.rect(x + 1, y + 1, 3, 1, 'k')
    c.px(x + 7, y + (1 if tilt else 0), 'r'), c.px(x + 8, y + 2 - (1 if tilt else 0), 'b')


def cable(c, x, y):
    c.line(x, y, x + 4, H - 1, 'G'), c.rect(x + 4, H - 1, TX + 1 - x - 4, 1, 'G')


def playing(c, i, screen, eyes='open', look=(1, 0), mouth=None, lean=0, mash=True, glow='c'):
    m = i % 2 if mash else 0
    p = clawd(c, AX, H, eyes=eyes, look=look, mouth=mouth, legs='sit', sx=lean,
              la=(0, 5 + m, 3, 3), ra=(0, 5 + (1 - m if mash else 0), 3, 3))
    tv(c, screen)
    if glow and i % 4 < 3:                                       # the screen lights his side
        c.rect(p['left'] + 15, p['top'], 1, 4, glow)
    cable(c, p['left'] + 12, p['top'] + 10)
    pad(c, p, p['top'] + 7, m)
    c.rect(p['left'] + 1, p['top'] + 7, 2, 3, 's'), c.rect(p['left'] + 13, p['top'] + 7, 2, 3, 's')
    return p


s = Strip('game_in', W, H, AX, 12, False, 'a television drops in with its console, he sits down with the controller, the screen warms up')
for i in range(30):
    c = s.new()
    if i < 18:
        y = [-30, -17, -6, 0, -2, 0][min(5, max(0, i - 2))] if i >= 2 else -40
        eyes, look = ('open', (0, 0)) if i < 2 else ('open', (1, -1)) if i < 5 else ('wide', (1, 0)) if i < 8 else ('shine', (1, 0)) if i < 14 else ('happy', (0, 0))
        hop = [0, 2, 3, 2, 0][i - 13] if 13 <= i < 18 else 0
        clawd(c, AX, H, eyes=eyes, look=look, dy=hop + (2 if i == 6 else 0), la='up' if hop else 'out', ra='up' if hop else 'out')
        tv(c, None, y=y, on=False)
        if i in (5, 6, 7):
            for x in (TX - 2, TX + 21): puff(c, x + (-1 if x < TX else 1) * (i - 5), H - 2 - (i - 5), [2, 1, 0][i - 5])
    else:
        k = i - 18
        if k < 2:
            p = clawd(c, AX, H, eyes='happy', legs='sit', flat=1 if k == 0 else 0, la='low', ra='low')
            tv(c, None, on=False)
        else:
            def warm(put, k=k):
                if k < 4: put(0, 4, 13, 1, 'W')
                elif k < 7:
                    for j in range(SH):
                        for a in range(SW):
                            put(a, j, 1, 1, 'lgGWk'[(a * 7 + j * 5 + k * 3 + a * j) % 5])
                elif k < 10: put(0, 0, SW, SH, 'n'), put(3, 3, 7, 2, 'q'), put(4, 6, 5, 1, 'W' if k % 2 else 'b')
                else: runner(0)(put)
            playing(c, i, warm, mash=False, glow='c' if k > 3 else None)

s = Strip('game_play', W, H, AX, 12, True, 'he plays: a little Clawd hops over spikes and blocks, his thumbs mash, the screen lights his side')
for i in range(24):
    c = s.new()
    jump = any(-1 <= (st - i) % 24 - 4 <= 4 for st in (10, 22))
    playing(c, i, runner(i), lean=1 if jump else 0, eyes='shut' if i in (17,) else 'open')

s = Strip('game_boss', W, H, AX, 12, True, 'the boss: eyes narrowed, tongue out, leaning into it, mashing')
for i in range(16):
    c = s.new()
    p = playing(c, i, boss(i), eyes='angry', lean=[2, 2, 3, 3, 2, 2, 1, 1][i % 8], mouth='tongue', glow='H' if i % 8 in (3, 4) else 'c')
    if i % 8 < 5: c.px(p['left'] - 2 - i % 8 // 2, 10 - i % 8, 'y'), c.px(p['left'] - 2 - i % 8 // 2, 11 - i % 8, 'y')   # sweat flying

s = Strip('game_lose', W, H, AX, 10, False, 'game over: he freezes, slumps over the controller, then picks himself up, determined')
for i in range(34):
    c = s.new()
    over = picture('k', LOST) if i % 6 < 4 or i > 20 else picture('R')
    if i < 3: scr = picture('R' if i % 2 else 'W')
    elif i < 29: scr = over
    else: scr = runner(0)
    if i < 8: kw = dict(eyes='wide', look=(1, 0), mouth='o' if i > 2 else None)
    elif i < 18: kw = dict(eyes='squeeze' if i < 12 else 'sad', look=(0, 0), mouth='wavy')
    elif i < 24: kw = dict(eyes='shut', mouth='frown', lean=1 if i % 2 else -1)
    else: kw = dict(eyes='angry', look=(0, 0), mouth='line')
    if 8 <= i < 18:                                              # slumped
        p = clawd(c, AX, H, legs='sit', flat=2 if i < 16 else 1, la='low', ra='low', **kw)
        tv(c, scr); cable(c, p['left'] + 12, p['top'] + 8); pad(c, p, H - 5)
        for k in range(3): c.put(['GGGGG', '.GGG.'] if k == 1 else ['GGG'], p['left'] + 3 + k * 3, p['top'] - 6 + k % 2)     # a little black cloud
        if i % 2: c.px(p['left'] + 5, p['top'] - 3, 'b'), c.px(p['left'] + 9, p['top'] - 2, 'b')
        else: c.px(p['left'] + 7, p['top'] - 2, 'b'), c.px(p['left'] + 11, p['top'] - 3, 'b')
    else:
        playing(c, i, scr, mash=False, glow=None, **kw)

s = Strip('game_win', W, H, AX, 10, False, 'victory: a star fills the screen, he jumps up, arms in the air, confetti falling')
CONF = [(3, 'q'), (9, 'h'), (15, 'b'), (21, 'e'), (6, 'r'), (12, 'y'), (18, 'q'), (25, 'h'), (1, 'e'), (27, 'p')]
for i in range(40):
    c = s.new()
    scr = picture(['q', 'W', 'n'][i] if i < 3 else 'n' if i % 8 < 5 else 'P', STAR if i >= 3 else ())
    if i < 3 or i >= 36:
        playing(c, i, scr, mash=False, eyes='shine' if i < 3 else 'happy', look=(1, 0) if i < 3 else (0, 0), mouth='smile' if i >= 36 else 'o', glow='F')
    else:
        k = i - 3
        hop = [0, 3, 5, 6, 5, 3, 0, 0][k % 8] if k < 24 else 0
        p = clawd(c, AX, H, eyes='happy' if k % 16 < 12 else 'star', mouth='D', dy=hop, legs='wide' if hop > 2 else 'stand',
                  flat=1 if k < 24 and k % 8 == 7 else 0, la='high' if k < 24 or k % 4 < 2 else 'out', ra='high' if k < 24 or k % 4 >= 2 else 'out', sx=0 if k < 24 else (1 if k % 4 < 2 else -1))
        tv(c, scr)
        c.put(['lkllllrl', 'kkkllbll', 'lk....ll'], AX - 4, H - 3)   # the controller left on the floor
    if i >= 3:
        for n, (x, ch) in enumerate(CONF):
            y = (i - 3) * 1.1 - (n * 5) % 11
            if 0 <= y < H - 1: c.px(x + round(math.sin(y * .7 + n)), round(y), ch), c.px(x + 1 + round(math.sin(y * .7 + n)), round(y), ch) if n % 2 else None

s = Strip('game_out', W, H, AX, 12, False, 'he switches it off, the picture shrinks to a dot, he stretches and the set goes')
for i in range(30):
    c = s.new()
    def off(put, i=i):
        put(0, 0, SW, SH, 'k')
        if i < 3: put(0, 4, 13, 2, 'W')
        elif i < 6: put(6 - (6 - i), 4, 1 + 2 * (6 - i), 1, 'W')
        elif i < 8: put(6, 4, 1, 1, 'l')
    if i < 9:
        playing(c, i, off, mash=False, eyes='open' if i < 6 else 'shut', glow=None)
    else:
        k = i - 9
        stretch = 3 <= k < 10
        clawd(c, AX, H, eyes='shut' if stretch else 'open' if k > 13 else 'happy', mouth='O' if 4 <= k < 9 else None, la='high' if stretch else 'out', ra='high' if stretch else 'out', dy=1 if 5 <= k < 9 else 0)
        if k < 9: tv(c, off)
        poof(c, TX + 10, 15, 22, 18, k - 8)
