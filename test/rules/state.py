"""One pass in both programs with the same keys and random numbers, and the difference."""
import sys,random,ctypes as C
sys.path[:0]=['tools/map','test/rules']
import p3; from p3 import *
from ours import M, R
u8 = lambda n: R.at(C.c_ubyte, n)
I = lambda n: C.c_int.in_dll(R.dice, n)
dice = (C.c_ubyte * 4096).in_dll(R.dice, 'dice')
class Act(C.Structure): _fields_=[('x',C.c_ubyte),('y',C.c_ubyte),('dir',C.c_byte),('frame',C.c_ubyte)]
man,foe,shot=(R.at(Act,n) for n in('man','foe','shot'))
heroes=R.at((C.c_ubyte*(43*8)),'heroes'); order=R.at((C.c_ubyte*9),'order'); things=R.at((C.c_ubyte*440),'things'); kills=R.at((C.c_ubyte*12),'kills')
SIMPLE={'room':0xbb8b,'level':0xbc0c,'scroll_x':0xbb8c,'room_w':0xbb8d,'staff':0xcc2c,'magius':0xcc2d,'held':0x9147,'jump':0xbbdc,'far_mode':0xbbe9,'fight':0xbbf5,'far_keys':0xbbea,'fight_keys':0xbbf6,'far_wait':0xbbf4,'launch':0xbba8,'dragon':0x75f2,'thrown':0x75f3,'foe_on':0xbba6,'shot_on':0xbba7}
def theirs():
    w={k:peek(a) for k,a in SIMPLE.items()}
    m=peek(0xbb5f,10); hl=m[0]|m[1]<<8
    w['man']=(m[7],((hl-0xf000)//32)&255,m[8] if m[8]<128 else m[8]-256,m[2])
    if w['foe_on']:
        f=peek(0xbb69,14); w['foe']=(f[7],f[8],f[2]); w['foe_t']=(f[12],f[13]) if w['foe_on']==255 else 0
    if w['shot_on'] :
        s=peek(0xbb77,12); w['shot']=(s[7],s[8],s[10],(s[3]|s[4]<<8) if w['shot_on']!=0x20 else 0xbf05) 
    w['heroes']=peek(0xbc10,43*8); w['order']=peek(0xbd68,8); w['kills']=peek(0xbdcf,12); w['things']=peek(0xb9d1,4*99)
    return w
def ours():
    w={k:u8(k).value for k in SIMPLE}
    w['man']=(man.x,man.y,man.dir,man.frame)
    if w['foe_on']: w['foe']=(foe.x,foe.dir&255,foe.frame); w['foe_t']=(u8('foe_type').value,u8('foe_health').value) if w['foe_on']==255 else 0
    if w['shot_on']: w['shot']=(shot.x,shot.dir&255,u8('shot_age').value,R.at(C.c_ushort,'shot_look').value)
    w['heroes']=bytes(heroes); w['order']=bytes(order)[:8]; w['kills']=bytes(kills); w['things']=bytes(things)[:4*99]
    return w
def diff(a,b):
    out=[]
    for k in a:
        if a[k]!=b.get(k):
            if isinstance(a[k],bytes): out.append(k+':'+' '.join(f'{i}:{x:02x}/{y:02x}' for i,(x,y) in enumerate(zip(a[k],b[k])) if x!=y)[:200])
            else: out.append(f'{k}: orig {a[k]} ours {b.get(k)}')
    return out
KEY={1:'P',2:'O',4:'A',8:'Q',16:'0'}
def setkeys(k):
    up()
    for b,c in KEY.items():
        if k&b: down(c)
START=open('build/rules/play.st','rb').read()
def begin():
    load((C.c_ubyte*len(START)).from_buffer_copy(START)); up()
    poke(0x8b30,0xc9)                      # no delays
    steps(4000000,0x80cc)
    I('dice_n').value=0; I('dice_at').value=0; R.rules_start(); R.rules_begin()
    u8('staff').value=peek(0xcc2c); u8('magius').value=peek(0xcc2d); man.frame=peek(0xbb61)
def pass_(k,log):
    """both do one pass"""
    setkeys(k); n=0; waits=0; ks=None
    steps(1)
    while True:
        pc=steps(6000000,0x80cc,0x8f85,0x80cf,0x937a,0xce10)
        if pc==0x80cf and ks is None: ks=peek(0x88ce)
        elif pc==0x8f85: dice[n]=(reg('af')>>8)&255; n+=1
        elif pc==0x937a:
            waits+=1; down('0')
            steps(3000000,0x9389,0x938a); setkeys(k)
        elif pc==0xce10: return 'end'
        elif pc==0x80cc: break
        elif pc==-1: return 'stuck at %04x'%reg('pc')
        steps(1)
    I('dice_n').value=n; I('dice_at').value=0; I('dice_over').value=0
    u8('keys').value=ks; R.rules_pass(); ev=u8('event').value
    if u8('restart').value: R.rules_begin()
    a,b=theirs(),ours(); d=diff(a,b)
    if I('dice_at').value!=n or I('dice_over').value: d.append(f"dice: orig {n} ours {I('dice_at').value}+{I('dice_over').value}")
    log.append((ks,a['man'],a.get('foe'),a['room'],ev))
    return d
