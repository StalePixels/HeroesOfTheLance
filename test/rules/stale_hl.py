#!/usr/bin/env python3
"""Lists places where zsdcc may have lost HL: stale_hl.py NEX MAP

z88dk's zsdcc can turn a compare with a variable into `ld hl,VARIABLE` and an
operation with (hl), although HL has a value that the code uses after it. This
looks for that pair in every function of the program, and follows each way on from
it to a use of HL before the next load of it. A function that returns a value has it
in L, so its end is a use too. It leaves
out the forms that are right: the high byte of the same variable, and a result
that goes back to it. Each place that it lists needs a look at the source."""
import os
import re
import sys
sys.path[:0] = ['tools/map', 'test/rules']
os.environ['HOTL_NEX'], os.environ['HOTL_MAP'] = sys.argv[1:3]
from ours import R
from z80dis import dis

code = {}
for l in open(sys.argv[2]):
    m = re.match(r'(\w+)\s+= \$(\w+) ; addr, (\w+), , (\w+), (\w+), (src/\S+?):', l)
    if m and ('code_compiler' in m[5] or 'BANK' in m[5]):
        code.setdefault(m[5], []).append((int(m[2], 16) & 0xFFFF, m[1], m[6]))
ALU = re.compile(r'(add|adc|sub|sbc|and|xor|or|cp) \(hl\)$')
SETS = re.compile(r'(ld hl,|pop hl|ld h,|ld l,|call|ret|jp \(hl\)|ex de,hl|jp [0-9a-f]{4}|jr [0-9a-f]{4}|exx)')
READS = re.compile(r'(push hl|ld [bcdea],[hl]$|(inc|dec) hl|add hl|(sbc|adc) hl|ld a,\(hl\)|ld [bcde],\(hl\)|ld \(hl\)|(inc|dec) \(hl\)|(add|adc|sub|sbc|and|xor|or|cp) [hl(]|ld \([0-9a-f]+\),hl)')
found = 0
texts = {}


def owner(at, places):
    """The function that a label is in."""
    names = [n for a, n, _ in places if a <= at and not re.search(r'_l_\w+_\d{5}$', n)]
    return re.sub(r'^\w+?_c__|^_', '', names[-1]) if names else '?'


def returns(name, source, at):
    """Whether the function at this address has a result."""
    if source not in texts:
        texts[source] = open(source).read()
    f = owner(at, here)
    d = re.search(r'^((?:static |extern )*)(void\s+\*?|[\w ]+?[ *]+)' + re.escape(f) + r'\(', texts[source], re.M)
    return bool(d) and d[2].strip() != 'void'


def section_has(a):
    return here[0][0] <= a <= here[-1][0] + 64


for section, places in sorted(code.items()):
    places.sort()
    here = places
    bank = re.match(r'BANK_(\d+)(_H)?', section)
    if bank:
        base = 16384 * int(bank[1]) + (8192 if bank[2] else 0) - 0xC000
        read = lambda a, base=base: R.pages[base + a]
    else:
        read = lambda a: R.pages[{4: 4, 5: 5}.get(a >> 13, 255) * 8192 + (a & 8191)]

    class Memory:
        def __getitem__(self, a):
            return read(a & 0xFFFF)

    m = Memory()
    done = set()
    for n, (at, name, source) in enumerate(places):
        end = places[n + 1][0] if n + 1 < len(places) else at + 64
        a, before = at, ''
        while a < end:
            t, size, *_ = dis(m, a)
            if ALU.match(t) and re.match(r'ld hl,[0-9a-f]{4}$', before) and a not in done:
                done.add(a)
                todo, seen, hit = [(a + size, True)], set(), None
                while todo and not hit:
                    b, first = todo.pop()
                    while b not in seen and len(seen) < 400:
                        seen.add(b)
                        u, k, flow, to = dis(m, b)
                        if re.match(r'ld [hl],\(i', u):
                            break
                        if '(ix' in u or '(iy' in u:
                            b, first = b + k, False
                            continue
                        if u.startswith('ret'):
                            if returns(name, source, b):
                                hit = b, u + ' with a value'
                            if u == 'ret':
                                break
                        elif READS.match(u):
                            v = dis(m, b + k)[0]
                            w = dis(m, b + k + dis(m, b + k)[1])[0]
                            # the high byte of the same variable, or the result back to it
                            if not ((u == 'inc hl' and any(ALU.match(q) or q.endswith(',(hl)') for q in (v, w))) or (first and u == 'ld (hl),a')):
                                hit = b, u
                            break
                        elif flow in ('jp', 'jr', 'jc') and to is not None:
                            if section_has(to):
                                todo.append((to, False))
                            if flow == 'jp':
                                break
                        elif SETS.match(u) or flow == 'end':
                            break
                        b, first = b + k, False
                if hit:
                    print(f'{source}: {owner(at, places)} at {a - 3:04X}: {before}; {t}; ... {hit[0]:04X} {hit[1]}')
                    found += 1
            before = t
            a += size
sys.exit(found > 0)
