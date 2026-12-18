"""Christmas (Clawd.christmas): he builds a snowman. He rolls its base across the floor, sets the middle and the head on it (the head on a
hop), gives it coal eyes, a carrot, stick arms, a red scarf and a top hat, then stands by it in the falling snow."""
import math

from .kit import Strip, clawd, heart, poof, spark

W, H, AX = 50, 40, 12
SX = 37                                                   # the snowman's middle
BALLS = [(5, H - 6), (4, H - 14), (3, H - 20)]            # radius, middle row: base, middle, head
HEAD = BALLS[2]


def ball(c, x, y, r, turn=0):
    """A snowball of radius r centred on (x, y), shaded underneath; turn spins two flecks round it as it rolls."""
    if r <= 0:
        c.px(x, y, 'W')
        return
    for j in range(-r, r + 1):
        for i in range(-r, r + 1):
            d = (i * i + j * j) / (r * r + r * .8)
            if d <= 1:
                c.px(x + i, y + j, 'l' if (i * .5 + j) / r > .45 and d > .35 else 'W')
    if r >= 2:
        for k in (0, math.pi):
            a = turn + k
            c.px(x + round(math.cos(a) * (r - 1) * .7), y + round(math.sin(a) * (r - 1) * .7), 'l')


def snowman(c, parts=3, eyes=False, nose=False, arms=False, scarf=False, hat=False, wave=0):
    """What stands of it so far; wave lifts its stick arm (the admire loop's wink)."""
    for r, y in BALLS[:parts]:
        ball(c, SX, y, r)
    r, y = HEAD
    if eyes:
        c.px(SX - 1, y - 1, 'k'), c.px(SX + 1, y - 1, 'k')
        for dx in (-1, 0, 1): c.px(SX + dx, y + 2 - (dx == 0), 'k') if dx else c.px(SX, y + 2, 'k')
    if nose: c.px(SX + 1, y, 'f'), c.px(SX + 2, y, 'f'), c.px(SX + 3, y + 1, 'f')
    if arms:
        my = BALLS[1][1]
        c.line(SX - 4, my - 1, SX - 8, my - 4, 'T'), c.px(SX - 9, my - 5, 'T'), c.px(SX - 7, my - 5, 'T')
        tip = [(SX + 8, my - 4), (SX + 8, my - 6), (SX + 7, my - 7)][wave]
        c.line(SX + 4, my - 1, tip[0], tip[1], 'T'), c.px(tip[0] + 1, tip[1] - 1, 'T'), c.px(tip[0] + 1, tip[1] + 1, 'T')
    if scarf:
        sy = y + 3
        c.rect(SX - 3, sy, 7, 2, 'r'), c.rect(SX - 3, sy + 1, 7, 1, 'R')
        c.rect(SX + 2, sy + 1, 2, 4, 'r'), c.px(SX + 3, sy + 4, 'R'), c.px(SX + 2, sy + 5, 'q'), c.px(SX + 3, sy + 5, 'q')
    if hat:
        top = y - r - 1
        c.rect(SX - 4, top, 9, 1, 'G'), c.rect(SX - 2, top - 4, 5, 4, 'G'), c.rect(SX - 2, top - 1, 5, 1, 'r'), c.px(SX - 2, top - 4, 'g')


def flakes(c, i, n=9):
    """Snow falling round them."""
    for k in range(n):
        x = (k * 11 + 3) % W
        y = (i * (1 + k % 2) + k * 7) % (H - 2)
        c.px(x + (1 if (i + k) % 6 < 3 else 0), y, 'W' if k % 3 else 'y')


s = Strip('snowman_in', W, H, AX, 10, False, 'snow on the ground: he looks down, crouches, and pats a little snowball together at his feet')
for i in range(24):
    c = s.new()
    if i < 4: clawd(c, AX, H, eyes='open', look=(0, 1) if i > 1 else (0, 0))
    elif i < 8: clawd(c, AX, H, eyes='open', look=(1, 1), crouch=2, la='low', ra='low')
    else:
        k = i - 8
        r = min(2, k // 5)
        p = clawd(c, AX, H, eyes='happy' if k % 6 < 3 else 'open', look=(1, 1), crouch=2, la='low', ra=(0, 8, 3, 3) if k % 4 < 2 else (0, 7, 3, 3))
        ball(c, AX + 12 + r, H - 1 - r, r)
        if k % 6 == 2: spark(c, AX + 12, H - 6 - r, 1, 'W', 'y')

s = Strip('snowman_roll', W, H, AX, 10, False, 'he pushes the snowball across the floor; it grows as it rolls into a big base')
n = 34
for i in range(n):
    c = s.new()
    t = i / (n - 1)
    r = 2 + round(3 * t)
    bx = round(AX + 14 + (SX - AX - 14) * t)
    ball(c, bx, H - 1 - r, r, turn=i * .6)
    ax = bx - r - 11
    p = clawd(c, ax, H, eyes='shut' if i % 8 < 2 else 'open', look=(1, 0), legs='walkA' if i % 2 else 'walkB', la='out', ra=(0, 6, 3, 3), sx=1)
    if i % 3 == 0: c.px(bx - r - 1 - (i % 2), H - 1, 'W')            # snow kicked up behind the ball

s = Strip('snowman_stack', W, H, AX, 10, False, 'he pats the middle together, lifts it over his head and sets it on; then the head, on a hop')
for i in range(68):
    c = s.new()
    part = 1 if i < 34 else 2
    k = i % 34 - 4
    r, ty = BALLS[part]
    ball(c, SX, BALLS[0][1], BALLS[0][0])
    if part == 2: ball(c, SX, BALLS[1][1], BALLS[1][0])
    far, near = SX - 23, SX - 14                          # where he pats it, where he lifts it from
    if k < 0:                                             # a few steps back, for room
        start = SX - 16 if part == 1 else near
        clawd(c, round(start + (far - start) * (k + 5) / 4), H, eyes='open', look=(1, 1), legs='walkA' if k % 2 else 'walkB')
    elif k < 10:                                          # patting it together in front of him
        rr = min(r, 1 + k // 3)
        p = clawd(c, far, H, eyes='happy' if k % 4 < 2 else 'open', look=(1, 1), crouch=2, la='low', ra=(0, 7, 3, 3) if k % 2 else (0, 8, 3, 3))
        ball(c, far + 12 + rr, H - 1 - rr, rr)
    elif k < 24:                                          # up over his hat, a few steps, onto the snowman
        u = k - 10
        ax = round(far + (near - far) * min(1, u / 5))
        hop = [0, 0, 0, 0, 0, 0, 1, 2, 3, 3, 2, 1, 0, 0][u] * (2 if part == 2 else 1)
        p = clawd(c, ax, H, eyes='shut' if u < 2 else 'open', look=(1, -1), la='high', ra='high', dy=hop, legs='walkA' if 0 < u < 5 and u % 2 else 'stand',
                  mouth='o' if 6 <= u < 10 else None)
        held = (ax, p['top'] - 8 - r)
        t = min(1, max(0, (u - 7) / 5))
        bx, by = round(held[0] + (SX - held[0]) * t), round(held[1] + (ty - held[1]) * t * t)
        if u < 2: bx, by = far + 12 + r - round((far + 12 + r - ax) * u / 2), H - 1 - r - round((H - 1 - r - held[1]) * u / 2)
        ball(c, bx, by, r)
        if t < 1: c.rect(p['lh'][0], p['top'] - 8, 2, 4, '#'), c.rect(p['rh'][0] - 1, p['top'] - 8, 2, 4, '#')   # his paws up to it
    else:                                                 # it sits; he dusts off his paws
        u = k - 24
        ball(c, SX, ty, r)
        p = clawd(c, near, H, eyes='happy', look=(1, 0), la=(-2, 4, 3, 3) if u % 2 else 'out', ra=(-2, 4, 3, 3) if u % 2 else 'out')
        if u % 2: c.px(near - 1, p['top'] + 2, 'W'), c.px(near + 2, p['top'] + 1, 'W')

s = Strip('snowman_face', W, H, AX, 8, False, 'two coal eyes and a smile, a carrot nose, stick arms, a red scarf, and a top hat set on a hop')
steps = ['eyes', 'nose', 'arms', 'scarf', 'hat']
for i in range(60):
    c = s.new()
    k, u = i // 12, i % 12
    have = {name: steps.index(name) < k or (steps.index(name) == k and u >= 7) for name in steps}
    snowman(c, eyes=have['eyes'], nose=have['nose'], arms=have['arms'], scarf=have['scarf'], hat=have['hat'])
    ax = SX - 14
    what = steps[k]
    hop = [0, 0, 2, 4, 6, 7, 7, 6, 4, 2, 0, 0][u] if what == 'hat' else 0
    up = what in ('eyes', 'nose', 'hat')
    arm = (0, -2, 3, 6) if up and 3 <= u < 8 else (0, 3, 4, 3) if 3 <= u < 8 else 'out'
    p = clawd(c, ax + (1 if 3 <= u < 8 else 0), H, eyes='open' if u < 7 else 'happy', look=(1, -1 if up else 0), ra=arm, la='out', dy=hop,
              mouth='o' if u in (5, 6) else 'smile' if u >= 9 else None)
    hx, hy = p['rh']
    if u < 7:                                             # what he holds: coal, the carrot, two twigs, the scarf, the hat
        if what == 'eyes': c.px(hx + 1, hy - 1, 'k'), c.px(hx + 2, hy - 1, 'k')
        elif what == 'nose': c.px(hx + 1, hy - 1, 'f'), c.px(hx + 2, hy - 1, 'f')
        elif what == 'arms': c.line(hx + 1, hy - 3, hx + 1, hy + 1, 'T'), c.line(hx + 2, hy - 3, hx + 3, hy + 1, 'T')
        elif what == 'scarf': c.rect(hx + 1, hy - 1, 3, 2, 'r'), c.px(hx + 2, hy + 1, 'R')
        else: c.rect(hx, hy - 4, 5, 1, 'G'), c.rect(hx + 1, hy - 8, 3, 4, 'G'), c.rect(hx + 1, hy - 5, 3, 1, 'r')
    if u in (7, 8): spark(c, SX + (6 if what in ('arms',) else 4), HEAD[1] - (6 if what == 'hat' else 2), 1 if u == 7 else 2, 'q', 'W')

s = Strip('snowman_admire', W, H, AX, 6, True, 'side by side in the falling snow; the snowman seems to wave, he waves back')
for i in range(24):
    c = s.new()
    flakes(c, i)
    wave = [0, 1, 2, 1][i // 2 % 4] if 8 <= i < 16 else 0
    snowman(c, eyes=True, nose=True, arms=True, scarf=True, hat=True, wave=wave)
    back = 12 <= i < 18
    p = clawd(c, SX - 14, H, eyes='happy' if 8 <= i < 18 else 'open' if i % 12 != 5 else 'shut', look=(1, -1 if i < 8 else 0), la='out',
              ra=(0, -2 - (i % 2), 3, 6) if back else 'out', mouth='D' if back else None)
    if i in (18, 19, 20): heart(c, SX - 8, p['top'] - 3 - (i - 18), big=i > 18)

s = Strip('snowman_out', W, H, AX, 10, False, 'a hug, a wave goodbye, and the snowman goes in a puff of snow')
for i in range(30):
    c = s.new()
    if i < 16: snowman(c, eyes=True, nose=True, arms=True, scarf=True, hat=True)
    poof(c, SX, H - 13, 18, 28, i - 14)
    if i < 8:
        p = clawd(c, SX - 14 + min(2, i), H, eyes='shut' if i >= 2 else 'happy', la='out', ra=(0, 2, 3, 3), mouth='smile')
        if 2 <= i < 7: heart(c, SX - 6, p['top'] - 4 - (i - 2) // 2, big=i > 3)
    elif i < 16:
        p = clawd(c, SX - 14 - (i - 8), H, eyes='happy', ra=(0, -2 - (i % 4 < 2), 3, 6), la='out', legs='walkA' if i % 2 else 'stand')
    else:
        x = max(AX, SX - 22 - (i - 16) * 2)
        clawd(c, x, H, eyes='open' if i < 27 else 'happy' if i < 29 else 'open', look=(1, 0) if i < 24 else (0, 0), legs='walkA' if x > AX and i % 2 else 'stand')
