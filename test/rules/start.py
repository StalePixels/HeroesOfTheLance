"""Starts the original from its disk and leaves it in play: build/rules/play.st."""
import sys
sys.path[:0] = ['tools/map', 'test/rules']
from p3 import *
reset(); run(150); down('\n'); run(5); up(); run(395)         # the +3 menu, and the load
tap('\n', 6, 60); down('1'); run(6); up(' '); run(20)
down('1'); run(30); up(); run(540)                             # no pages of the heroes
v = peek(0x9444 + 5 * peek(0x9504) + peek(0x9503))            # the answer
for d in '%x' % v:
    tap(d, 8, 30)
tap('\n', 8, 30)
run(1500)
assert peek(0xBB8B) == 1, 'the original is not in play'
open('build/rules/play.st', 'wb').write(bytes(save()))
