"""A song on the guitar: tuning, verse, chorus, solo, and a rose at the end."""
import math

from .kit import Strip, clawd, heart, note, poof, spark

W, H, AX = 44, 30, 20
# an acoustic guitar, the neck up to the right: its corner is at (his left - 3, his top + 4) when he holds it
GUITAR = '''
...........................ll..
........................l.tttl.
.......................ttttt...
......................ttttl....
....................TTT........
..................TTT..........
...uuuu........TTTT............
..uUUUUuuuu..TTTT..............
.uUUUUUUUUUuTTT................
.uUUUUUtkUUTTTu................
.uUUUUUkkUTUUUu................
.uUUtUUUUUUUUu.................
..uUUttUUuuuu..................
...uuuuuu......................'''
NOTES = 'hqybe'


def strum(c, p, down, finger=0):
    """The guitar across him, one hand over the strings (down: at the bottom of the strum), the other on the neck."""
    x0, y0 = p['left'] - 2, p['top'] - 1
    c.put(GUITAR, x0, y0)
    sy = y0 + (10 if down else 7)
    c.rect(x0 - 2, sy - 2, 4, 3, '#'), c.rect(x0 + 1, sy - 1, 5, 3, '#'), c.rect(x0 + 1, sy + 2, 5, 1, 's')      # the strumming arm
    fx = x0 + 17 + finger
    fy = y0 + 6 - round(finger * .6)
    c.rect(fx, fy - 1, 3, 4, '#'), c.rect(fx, fy + 3, 3, 1, 's')                                                     # the hand on the neck


def floating(c, i, n=24, spread=1.0, count=4, kinds=NOTES, x=27, y=12):
    """Notes rising from the sound hole, one after the other; a whole cycle is n frames."""
    for k in range(count):
        q = ((i + k * n / count) % n) / n
        if q < .9:
            note(c, round(x + (k % 2 * 2 - 1) * q * 10 * spread + math.sin(q * 9 + k) * 1.5 - (8 if k % 2 == 0 else 0)), round(y - q * 14), kinds[k % len(kinds)], k % 2)


def playing(c, i, eyes='calm', mouth=None, lean=0, down=False, finger=0, **kw):
    p = clawd(c, AX, H, legs='sit', eyes=eyes, mouth=mouth, la='none', ra='none', sx=lean, **kw)
    strum(c, p, down, finger=finger)
    return p


s = Strip('guitar_in', W, H, AX, 12, False, 'he pulls out a guitar, sits down, tries a string: a sour note, he tunes it')
for i in range(40):
    c = s.new()
    if i < 8:
        pull = 2 <= i
        p = clawd(c, AX, H, eyes='open' if i < 6 else 'happy', look=(-1, 0) if pull and i < 6 else (0, 0), la='low' if pull else 'out', dy=[0, 0, 0, 0, 0, 2, 3, 1][i], ra='out')
        if 2 <= i < 5: poof(c, p['left'] - 4, p['top'] + 8, 8, 8, i - 2)
        if i >= 4: c.put(GUITAR, p['left'] - 2, p['top'] + [6, 2, 0, 0][i - 4]), c.rect(p['left'] - 3, p['top'] + 7, 4, 3, '#')
    elif i < 10: playing(c, i, eyes='happy', flat=1 if i == 8 else 0)
    elif i < 18:
        playing(c, i, eyes='open' if i < 13 else 'squeeze', look=(0, 1) if i < 13 else (0, 0), down=i >= 12)
        if i >= 13:
            x = 32 + (i - 13)
            note(c, x, 10 - (i - 13) // 2, 'g'), c.px(x + 4, 9 - (i - 13) // 2, 'g')
            c.put(['g..g', '.gg.', 'g..g'], 5 - (i - 13) // 2, 9 - (i - 13) // 2)
    elif i < 30:                                                   # turning a peg
        playing(c, i, eyes='half', look=(1, -1), mouth='tongue', finger=4 + i % 2, down=False)
        if i % 4 < 2: c.px(AX + 18, 8, 'q'), c.px(AX + 20, 6, 'q')
    else:
        playing(c, i, eyes='happy', mouth='smile', down=(i // 2) % 2 == 0)
        if i >= 32: note(c, 30 + (i - 32), 10 - (i - 32), 'q', 1)

s = Strip('guitar_play', W, H, AX, 8, True, 'a song: he strums and sways, eyes shut, notes rising on both sides')
for i in range(24):
    c = s.new()
    playing(c, i, eyes='calm' if i % 24 < 18 else 'happy', mouth=None if i % 24 < 18 else 'smile', lean=[0, 1, 1, 1, 0, 0, -1, -1, -1, 0, 0, 0][i // 2 % 12], down=i % 4 in (1, 2), finger=[0, 0, 3, 3, 1, 1][i // 4 % 6])
    floating(c, i)

s = Strip('guitar_sing', W, H, AX, 8, True, 'the chorus: he sings along, mouth wide open')
for i in range(24):
    c = s.new()
    playing(c, i, eyes='calm' if i % 12 < 8 else 'open', mouth='O' if i % 6 < 3 else 'o' if i % 6 < 5 else None, lean=[0, 1, 1, 0, -1, -1][i // 2 % 6], down=i % 4 in (1, 2), finger=[1, 1, 4, 4][i // 6 % 4])
    floating(c, i, count=5, spread=1.2)
    if i % 12 in (0, 1, 2, 3, 4, 5): heart(c, 4 - (i % 12) // 3, 10 - (i % 12))

s = Strip('guitar_solo', W, H, AX, 14, True, 'the solo: leaning back, eyes squeezed, the hand a blur, sparks off the strings')
for i in range(28):
    c = s.new()
    p = playing(c, i, eyes='squeeze' if i % 14 < 11 else 'star', mouth='line', lean=-2 if i % 14 < 7 else -1, down=i % 2 == 0, finger=[0, 2, 5, 3, 6, 4, 1][i % 7])
    floating(c, i * 2, n=28, count=5, spread=1.5)
    for k in range(4):
        a = (i * 1.3 + k * 1.57)
        r = 4 + (i + k) % 4
        c.px(p['left'] + 6 + math.cos(a) * r * 1.6, p['top'] + 8 - abs(math.sin(a)) * r, 'q' if k % 2 else 'W')
    if i % 14 in (3, 4): spark(c, AX + 18, 5, 2, 'q')
    if i % 14 in (9, 10): spark(c, 4, 8, 2, 'h')

ROSE = ['.rr', 'rRr', '.re', '..e', '.e.', 'e..']
s = Strip('guitar_out', W, H, AX, 10, False, 'the last chord, he stands and bows, a rose lands at his feet, the guitar goes')
for i in range(46):
    c = s.new()
    if i < 12:
        playing(c, i, eyes='calm' if i < 8 else 'happy', mouth='smile' if i >= 4 else None, down=i >= 2, lean=1 if i < 6 else 0)
        for k in range(4):
            if i >= 3: note(c, round(AX - 2 + math.cos(k * 1.57 + .8) * (5 + i * 1.4)), round(12 - abs(math.sin(k * 1.57 + .8)) * (i * 1.1)), NOTES[k], k % 2)
    elif i < 34:
        k = i - 12
        bow = 4 <= k < 11
        p = clawd(c, AX, H, eyes='calm' if bow else 'happy' if k < 16 else 'shine' if k < 18 else 'star' if k < 21 else 'happy', look=(1, 0), mouth=None if bow else 'smile', la='none', ra=(0, 6, 5, 3) if bow else 'out', flat=2 if bow and 5 <= k < 10 else 1 if bow else 0, dy=0)
        c.put(GUITAR, p['left'] - 4, H - 15), c.rect(p['left'] - 2, p['top'] + 5, 3, 3, '#')
        if 12 <= k:                                                # the rose: an arc from off stage to his hand
            q = min(1, (k - 12) / 5)
            rx, ry = (44 - q * 8, 14 - math.sin(q * 3.14) * 7) if q < 1 else (p['left'] + 18, p['top'] + 1)
            c.put(ROSE, round(rx), round(ry))
        if k >= 17: heart(c, p['left'] + 22, 7 - (k - 17) // 2, big=k > 18)
    else:
        k = i - 34
        p = clawd(c, AX, H, eyes='happy' if k < 7 else 'open')
        if k < 1: c.put(GUITAR, p['left'] - 4, H - 15); c.put(ROSE, p['left'] + 18, p['top'] + 1)
        poof(c, AX - 2, H - 9, 22, 12, k), poof(c, p['left'] + 19, p['top'] + 4, 4, 5, k)
