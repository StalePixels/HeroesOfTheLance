"""Our rules for the comparison: built for the desktop, or, with HOTL_NEX and HOTL_MAP
set, the compiled ones of the NEX in next.c. Both look the same to the tests."""
import ctypes as C
import os
import re
from original import Memory

M = Memory()


class Desktop:
    def __init__(self):
        self.lib = C.CDLL('build/rules/rules.so')
        C.memmove((C.c_ubyte * 65536).in_dll(self.lib, 'mem_main'), bytes(M.main), 65536)
        banks = (C.c_ubyte * 16384 * 8).in_dll(self.lib, 'mem_bank')
        for n, d in M.banks.items():
            C.memmove(banks[n], bytes(d), len(d))
        self.dice = self.lib

    def at(self, kind, name):
        return kind.in_dll(self.lib, name)

    def __getattr__(self, name):
        return getattr(self.lib, name)


class Compiled:
    ORDER = [5, 2, 0]           # the banks of a NEX in the order of the file, then 1, 3, 4, 6 and on

    def __init__(self, nex, link_map):
        self.dice = self.lib = C.CDLL('build/rules/next.so')
        self.pages = (C.c_ubyte * (256 * 8192)).in_dll(self.lib, 'pages')
        d = open(nex, 'rb').read()
        at = 512
        for b in self.ORDER + [1, 3, 4] + list(range(6, 112)):
            if d[18 + b]:
                C.memmove(C.addressof(self.pages) + b * 16384, d[at:at + 16384], 16384)
                at += 16384
        self.names = {}
        for l in open(link_map):
            m = re.match(r'_(\w+)\s+= \$(\w+) ; addr, public, , \w+, (\w+)', l)
            if m:
                self.names[m[1]] = int(m[2], 16) & 0xFFFF, m[3]
        mmu = (C.c_ubyte * 8).in_dll(self.lib, 'mmu')
        mmu[:] = [255, 255, 10, 11, 4, 5, 32, 33]
        put = lambda page, off, data: C.memmove(C.addressof(self.pages) + page * 8192 + off, bytes(data), len(data))
        put(48, 0, M.main[0x6000:0xE000])
        for n, page in ((1, 52), (3, 54), (4, 56), (6, 58), (7, 60)):
            put(page, 0, M.banks[n])
        for n in ('show_text', 'show_fall', 'show_dead', 'show_flash', 'show_order', 'show_half'):
            put(4 + ((self.names[n][0] - 0x8000) >> 13), self.names[n][0] & 0x1FFF, b'\xc9')
        C.c_int.in_dll(self.lib, 'dice_pc').value = self.names['random_byte'][0]

    def place(self, name):
        a, section = self.names[name]
        m = re.match(r'BANK_(\d+)', section)
        page = 2 * int(m[1]) + ((a - 0xC000) >> 13) if m else {2: 10, 3: 11, 4: 4, 5: 5}[a >> 13]
        return page * 8192 + (a & 8191)

    def at(self, kind, name):
        return kind.from_buffer(self.pages, self.place(name))

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)

        def call(*args):
            out = None
            raw = b''
            for a in args:
                if isinstance(a, C.Array):
                    out, a = a, self.names['menu_list'][0]
                    raw += a.to_bytes(2, 'little')
                else:
                    raw += bytes([a & 255])
            r = self.lib.next_call(self.names[name][0], raw, len(raw))
            if r:
                raise SystemExit(f'{name}: the program is lost at {r & 0xFFFF:04X}')
            if out is not None:
                C.memmove(out, C.addressof(self.pages) + self.place('menu_list'), 10)
            return C.c_int.in_dll(self.lib, 'result').value
        return call


R = Compiled(os.environ['HOTL_NEX'], os.environ['HOTL_MAP']) if os.environ.get('HOTL_NEX') else Desktop()
