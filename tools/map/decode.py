"""Decoders for everything that the original draws. See docs/map.md.

A picture is (width in bytes, height in lines, bytes by rows). The original
stores all of these by columns: one column of 8 pixels from top to bottom, then
the next.
"""
from original import Memory

LINES = 104                 # the view is 13 cells high
PIECES = 0x8B               # scenery pieces, numbered from 1
MAZE = 0x37                 # from this room on, a room is a list of changes to
MAZE_STRIPS = 0xDFE3        # this one
NO_PIECE = 0x75F2           # the address of a number that has no piece


def by_rows(w, h, data):
    return w, h, bytes(data[x * h + y] for y in range(h) for x in range(w))


# --- scenery ---------------------------------------------------------------

def piece(m, n):
    """Scenery piece n (from 1): pairs of bytes repeat after a marker byte."""
    i = n - 1
    bank = 7 if i >= 0x56 else 6
    mark = m[0x7451 + i]
    p = m.word(0x74DC + 2 * i)
    if p == NO_PIECE:
        return None, None
    w, h = m[0x7291 + 2 * i], m[0x7292 + 2 * i] * 8
    out = bytearray()
    start = p
    while len(out) < w * h:
        c = m.b(bank, p)
        p += 1
        if c == mark:
            k, a, b = m.b(bank, p, 3)
            p += 3
            out += bytes((a, b)) * k
        else:
            out.append(c)
    return by_rows(w, h, out[:w * h]), (bank, start, p - start)


def room(m, n):
    """The record of room n and its lists."""
    p = m.word(0x73A7 + 2 * n)
    b = lambda o: m.b(4, p + o)
    r = {'at': p, 'width': b(0), 'scenery': m.bword(4, p + 1), 'falls': m.bword(4, p + 3),
         'exits': m.bword(4, p + 5), 'monsters': m.bword(4, p + 7), 'walls': m.bword(4, p + 9),
         'compass': b(11)}
    s = []
    q = r['scenery']
    own = q
    if n >= MAZE:
        q = MAZE_STRIPS
    while m.b(4, q) != 0xFF:
        col, skip, lst = m.b(4, q), m.b(4, q + 1), m.bword(4, q + 2)
        if n >= MAZE and m.b(4, own) == col:
            lst = m.bword(4, own + 2)
            own += 4
        items = []
        a = lst
        while m.b(4, a):
            over = m.b(4, a) == 0xFF
            a += over
            items.append((m.b(4, a), m.b(4, a + 1), over))
            a += 2
        s.append((col, skip, lst, a + 1 - lst, items))
        q += 4
    r['strips'] = s
    r['scenery_end'] = (own if n >= MAZE else q) + 1
    return r


def draw_room(m, r, get):
    """The whole room as columns of 104 bytes: {column: bytearray}."""
    out = {}
    for col, _, _, _, items in r['strips']:
        for n, line, over in items:
            w, h, d = get(n)
            for x in range(w):
                c = out.setdefault(col + x, bytearray(LINES))
                for y in range(h):
                    v = d[y * w + x]
                    if line + y < LINES and (v or not over):
                        c[line + y] = v
    return out


# --- figures ---------------------------------------------------------------

def unpack(m, p, size, zeros, words, bank=3):
    """A figure: runs of zeros, and words from a dictionary."""
    b = lambda a: m.b(bank, a)
    zero = b(zeros)
    toks = []
    a = zeros + 1
    while not toks or b(a) != toks[0]:
        toks.append(b(a))
        a += 1
    nxt = {t: (toks + toks[:1])[i + 1] for i, t in enumerate(toks)}
    out = bytearray()
    while len(out) < size:
        c = b(p)
        p += 1
        if c == zero:
            out += bytes(b(p))
            p += 1
        elif c in nxt:
            q = words
            while b(q) != c:
                q += 1
            q += 1
            while b(q) != nxt[c]:
                if b(q) == zero:
                    q += 1
                    out += bytes(b(q))
                else:
                    out.append(b(q))
                q += 1
        else:
            out.append(c)
    return bytes(out[:size]), p


def frames(data, w, h):
    n = w * h * 8
    return [by_rows(w, h * 8, data[i:i + n]) for i in range(0, len(data) - n + 1, n)]


def hero(m, i):
    """The records and the three figure sets of hero i (0 to 7)."""
    a = 0xBC10 + 43 * i
    return bytes(m[a:a + 43])


def exits(m, r):
    """[first column, last column, room, down, new column], and the level."""
    out = []
    p = r['exits']
    while m.b(4, p):
        a, b, n, x = m.b(4, p, 4)
        out.append((a, b, n & 0x7F, n >> 7, x))
        p += 4
    return out, (m.b(4, p + 1), m.b(4, p + 2)), p + 3


def pairs(m, p):
    """A list of columns that ends with 0."""
    out = []
    while m.b(4, p):
        out.append(m.b(4, p))
        p += 1
    return out, p + 1


def rooms(m):
    """Every room that the exits and the falls lead to, from room 1."""
    out = {}
    todo = [1]
    while todo:
        n = todo.pop()
        if n in out:
            continue
        r = out[n] = room(m, n)
        r['out'], r['level'], _ = exits(m, r)
        todo += [x[2] for x in r['out']]
    return dict(sorted(out.items()))


if __name__ == '__main__':
    m = Memory()
    for n, r in rooms(m).items():
        falls, _ = pairs(m, r['falls'])
        walls, _ = pairs(m, r['walls'])
        q, mon = r['monsters'], []
        while m.b(4, q):
            mon.append('%d:%02x' % (m.b(4, q), m.b(4, q + 1)))
            q += 2
        print(n, 'w', r['width'], 'c', r['compass'], 'exits', r['out'], 'level', r['level'], 'falls', falls, 'walls', walls, 'mon', *mon)
