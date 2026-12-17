"""Drawing kit of Clawd's long activities: a canvas of palette characters, his body in any pose, clouds, notes, hearts, glints.
His body here is the specials' one (sprites.py): 16 cells wide, 12 tall, 4 rows of legs, arms 4x4. Strips face right."""
import math

PALETTE = {
    '#': 'D97757', 'B': 'D97757', 's': 'C36748', 'c': 'FFDEC0', 'o': '000000', 'm': '7A2E22',  # body ('B': he wears a hat of his own), its shade, light on him, eyes, mouth
    'w': 'F0EEE6', 'W': 'FFFFFF', 'l': 'C9C4BE', 'g': '8C8782', 'G': '5C5854', 'k': '2B2430',
    'h': 'EC5B86', 'H': 'F4B6C8', 'r': 'E5484D', 'R': 'A92D35', 'd': '5D1A23',
    'b': '6F8FD8', 'n': '3A4F96', 'N': '1C2447', 'y': '8FD3FF',
    'q': 'FFD56B', 'Q': 'D99A2B', 'f': 'FF9028', 'F': 'FFCF4D',
    't': '5D3A1E', 'T': '8A5A33', 'u': 'C98F55', 'U': 'E6BE8A',
    'e': '6DB35F', 'E': '3F7D45', 'p': '9B7FD4', 'P': '6A4FA3', 'a': '4FB3A9', 'A': '2F7A78',
}


class Canvas:
    """One frame: cells of PALETTE characters, '.' transparent; whatever falls outside is dropped."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.g = [['.'] * w for _ in range(h)]
        self.head = None  # where the Christmas hat sits (sprites.py hat_anchors): [centre, top row], None without one

    def px(self, x, y, ch):
        x, y = round(x), round(y)
        if ch != '.' and 0 <= x < self.w and 0 <= y < self.h:
            self.g[y][x] = ch

    def rect(self, x, y, w, h, ch):
        x, y, w, h = round(x), round(y), round(w), round(h)
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.px(i, j, ch)

    def put(self, art, x, y, flip=False, swap=None):
        """art: a drawing (text or rows of characters, '.' transparent) with its top left corner at (x, y); swap: {char: char}."""
        rows = art.strip('\n').split('\n') if isinstance(art, str) else art
        width = max(len(r) for r in rows)
        for j, row in enumerate(rows):
            row = row.ljust(width, '.')
            for i, ch in enumerate(row[::-1] if flip else row):
                self.px(x + i, y + j, (swap or {}).get(ch, ch))

    def line(self, x0, y0, x1, y1, ch):
        x0, y0, x1, y1 = (round(v) for v in (x0, y0, x1, y1))
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.px(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, ch)

    def rows(self):
        return [''.join(r) for r in self.g]


class Strip:
    """One animation, in drawing order: new() adds a blank frame to draw on. ax = the column of his middle, his feet stand on the last row."""
    all = []

    def __init__(self, name, w, h, ax, fps, loop, about):
        self.name, self.w, self.h, self.ax, self.fps, self.loop, self.about = name, w, h, ax, fps, loop, about
        self.frames = []
        Strip.all.append(self)

    def new(self):
        self.frames.append(Canvas(self.w, self.h))
        return self.frames[-1]


# eyes: (art, columns and rows off the resting place); the others are in eyes_at
EYES = {
    'open': (['oo', 'oo'], 0, 0),
    'wide': (['oo', 'oo', 'oo'], 0, -1),
    'half': (['oo'], 0, 1),
    'shut': (['oooo'], -1, 1),
    'happy': (['.oo.', 'o..o'], -1, 0),   # ^ ^
    'calm': (['o..o', '.oo.'], -1, 0),    # u u
    'shine': (['Wo', 'oo', 'oo'], 0, -1),
}


def eyes_at(c, left, top, kind, look=(0, 0)):
    """Both eyes; left, top = his head's corner, look = a shift in cells."""
    for right in (False, True):
        x, y = left + (12 if right else 2) + look[0], top + 2 + look[1]
        if kind == 'squeeze':    # > <
            c.put(['..o', 'oo.', '..o'] if right else ['o..', '.oo', 'o..'], x - right, y - 1)
        elif kind == 'sad':
            c.put(['oo.', '.oo'] if right else ['.oo', 'oo.'], x - (not right), y)
        elif kind == 'angry':
            c.put(['.oo', 'oo.'] if right else ['oo.', '.oo'], x - (not right), y)
        elif kind == 'x':
            c.put(['o.o', '.o.', 'o.o'], x - right, y - 1)
        elif kind == 'star':
            c.put(['.q.', 'qWq', '.q.'], x - right, y - 1)
        elif kind == 'wink':     # the far eye shut
            c.put(['oooo'] if right else ['oo', 'oo'], x - right, y + right)
        elif kind != 'none':
            art, dx, dy = EYES[kind]
            c.put(art, x + dx, y + dy)


MOUTHS = {'o': (['mm', 'mm'], 0, 0), 'O': (['.mm.', 'mmmm', 'mmmm', '.mm.'], -1, -1), 'smile': (['m..m', '.mm.'], -1, 0), 'line': (['mm'], 0, 0), 'D': (['mmmm', '.mm.'], -1, 0),
          'chewA': (['mm'], 0, 0), 'chewB': (['.', 'mm'], 0, 0), 'tongue': (['hh', 'hh'], 0, 0), 'wavy': (['.m.m', 'm.m.'], -1, 0), 'frown': (['.mm.', 'm..m'], -1, 0)}
# an arm is a block beside his body: (cells out from it, row below the head's top, width, height)
ARMS = {'out': (0, 4, 4, 4), 'low': (0, 6, 3, 4), 'up': (0, -1, 3, 6), 'high': (0, -4, 3, 9), 'mid': (0, 3, 4, 3)}
LEGS = {'stand': (0, 4, 10, 14), 'walkA': (1, 3, 11, 13), 'walkB': (-1, 5, 9, 15), 'wide': (-2, 3, 11, 16), 'left': (-2, 2, 8, 12), 'right': (2, 6, 12, 16)}
SEATED = ['...###s###ssss###s###...', '..###ss##ssssss##ss###..', '..####s####ss####s####..', '...###..###..###..###...']


def clawd(c, ax, floor, eyes='open', look=(0, 0), la='out', ra='out', legs='stand', dy=0, crouch=0, flat=0, body='#', mouth=None, sx=0):
    """Draws him, his middle on column ax and his feet on row floor - 1. la, ra: his left and right arm (ARMS, a block like theirs, or
    'none'); legs: LEGS, 'sit' or 'none'; dy lifts him, crouch shortens his legs, flat squashes him, sx leans his upper body.
    Returns {top, left: his head's corner, lh, rh: the middle of each hand}."""
    sit = legs == 'sit'
    tall = (10 if sit else 12) - flat
    top = floor - dy - (4 if sit else max(0, 4 - crouch)) - tall
    left = ax - 8
    wide = 1 if flat > 0 else 0
    if sit:
        c.put(SEATED, ax - 12, floor - dy - 4, swap={'#': body})
    elif legs != 'none':
        for i, off in enumerate(LEGS[legs]):
            lifted = legs in ('walkA', 'walkB') and (i + (legs == 'walkB')) % 2 == 1
            c.rect(left + off, top + tall, 2, max(0, 4 - crouch) - lifted, body)
    for j in range(tall):
        c.rect(left - wide + round(sx * (tall - j) / tall), top + j, 16 + 2 * wide, 1, body)
    pose = {'top': top, 'left': left + sx}
    for hand, arm, side in (('lh', la, -1), ('rh', ra, 1)):
        if arm == 'none':
            pose[hand] = (left + (0 if side < 0 else 15), top + 6)
            continue
        out, y, w, h = ARMS[arm] if isinstance(arm, str) else arm
        y = min(y, tall - 2)
        lean = round(sx * (tall - min(tall, max(0, y + h // 2))) / tall)
        x = left - wide - out - w + lean if side < 0 else left + 16 + wide + out + lean
        c.rect(x, top + y, w, h, body)
        pose[hand] = (x + (0 if side < 0 else w - 1), top + y + h // 2)
    bare = [r[:] for r in c.g]
    eyes_at(c, left + sx, top, eyes, look)
    c.g = [[new if old == body else old for new, old in zip(*rows)] for rows in zip(c.g, bare)]  # eyes never spill off his body
    if mouth:
        art, dx, dy = MOUTHS[mouth]
        c.put(art, left + sx + 7 + dx, top + 5 + dy)
    if body == '#':
        c.head = [left + sx + 8, top]
    return pose


CLOUDS = [['#'], ['.#.', '###', '.#.'], ['.##.', '####', '####', '.##.'], ['..##..', '.####.', '######', '######', '.####.', '..##..'],
          ['..####..', '.######.', '########', '########', '########', '.######.', '..####..']]


def puff(c, x, y, r, ch='w', edge='l'):
    """A round cloud of size r (0..4) centred on (x, y); edge: its shaded underside."""
    art = CLOUDS[r]
    left, top = round(x - len(art[0]) / 2), round(y - len(art) / 2)
    c.put(art, left, top, swap={'#': ch})
    if r >= 2 and edge:
        c.put([art[-1]], left, top + len(art) - 1, swap={'#': edge})


def poof(c, cx, cy, w, h, t):
    """A burst of clouds over a w x h box, t = 0..4 (nothing before or after): hides a prop that comes or goes."""
    if not 0 <= t <= 4:
        return
    spread, size = [.5, .9, 1.1, 1.3, 1.45][t], [2, 4, 3, 1, 0][t]
    for i, (dx, dy) in enumerate([(-.35, -.3), (.35, -.3), (0, 0), (-.4, .3), (.4, .3), (0, -.45), (0, .42)]):
        if t < 3 or i != 2:
            puff(c, cx + dx * w * spread, cy + dy * h * spread, max(0, size - (i % 2 if t < 4 else 0)))


def note(c, x, y, ch, pair=0):
    c.put([['.##', '.#.', '.#.', '##.', '##.'], ['.####', '.#..#', '.#..#', '##.##', '##.##']][pair], x, y, swap={'#': ch})


def heart(c, x, y, ch='h', big=False):
    c.put(['##.##', '#####', '#####', '.###.', '..#..'] if big else ['#.#', '###', '.#.'], x, y, swap={'#': ch})


def spark(c, x, y, r, ch='q', core='W'):
    """A four-pointed glint, arms of r cells."""
    for i in range(1, r + 1):
        for dx, dy in ((i, 0), (-i, 0), (0, i), (0, -i)):
            c.px(x + dx, y + dy, ch)
    c.px(x, y, core if r else ch)


def orbit(c, x, y, t, rx, n=2, size=0):
    """n little stars circling over a dizzy head."""
    for k in range(n):
        a = t + k * 2 * math.pi / n
        spark(c, round(x + math.cos(a) * rx), round(y + math.sin(a) * 2), size, 'q')
