"""The sound registers after each interrupt, of the original's player and ours."""
import sys;sys.path[:0]=['tools/map','test/rules']
from p3 import *; from original import Memory
M=Memory(); D=C.CDLL('build/rules/sound.so'); snd=(C.c_ubyte*0x9a0).in_dll(D,'snd'); regs=(C.c_ubyte*16).in_dll(D,'regs')
ay=(C.c_ubyte*16).in_dll(L,'ay')
def call(a,v=0):
    poke(0x7000,0xf3); setr('iff',0); setr('sp',0x6ffe); poke(0x6ffe,0); poke(0x6fff,0x71); setr('a',v); setr('pc',a)
    if steps(200000,0x7100)!=0x7100: raise SystemExit(str(globals().get('T'))+' orig hangs at %04x sp %04x'%(reg('pc'),reg('sp')))
def setup():
    reset(); bval('p7').value=0
    for a in range(0xa000,0xa9a0): poke(a,M.main[a])
    for a in range(0xa000,0xa67e):
        if M.main[a]==0xfb and M.main[a+1]==0xc9: poke(a,0)     # no EI: this machine has no handler
    C.memmove(snd,bytes(M.main[0xa000:0xa9a0]),0x9a0)
    for i in range(16): ay[i]=0; regs[i]=0
bad=0
def run_(name,start,ours,n):
    global bad
    setup(); call(0xa00a) ; D.player_reset(); start(); ours()
    for t in range(n):
        globals()['T']=t; call(0xa003); D.player_turn()
        a=[ay[i]&m for i,m in enumerate([255,15,255,15,255,15,31,63,31,31,31,255,255,15])]; b=[regs[i]&m for i,m in enumerate([255,15,255,15,255,15,31,63,31,31,31,255,255,15])]
        if a[7]&0x38==0x38: a[6]=b[6]=0
        if a!=b: print(name,'tick',t,'\n orig',a,'\n ours',b); bad+=1; return
    print(name,'same for',n)
for e in range(11): run_(f'effect {e}',lambda:call(0xa007,e),lambda:D.player_effect(e),300)
run_('tune 0',lambda:call(0xa000,0),lambda:D.player_tune(0),12000)
sys.exit(bad>0)
