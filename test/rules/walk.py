"""Random play from a random room, with a random hero."""
from state import *
import decode
RM=decode.rooms(M)
# level of each room: walk the exits with the level changes
LV={1:1}; todo=[1]
while todo:
    n=todo.pop()
    for e in RM[n]['out']:
        t=e[2]; l=RM[n]['level'][1] if RM[n]['level'][0]==t else LV[n]
        if t not in LV: LV[t]=l; todo.append(t)
def teleport(n,x,rnd):
    l=LV[n]
    poke(0xbb8b,n); poke(0xbc0c,l); poke(0xbb99,x); setr('iy',0xbb5f)
    sp=0x5b80-2; setr('sp',sp); poke(sp,0x5f); poke(sp+1,0x8c); setr('pc',0x7e41)
    poke(0xbba6,0); poke(0xbba7,0)
    while True:
        pc=steps(3000000,0x80cc,0x8f85); 
        if pc==0x80cc: break
        assert pc!=-1; steps(1)
    u8('room').value=n; u8('level').value=l; u8('foe_on').value=0
    R.foes_reset(l); R.room_enter(x); R.rules_begin()
def poke_hero(i,off,v):
    poke(0xbc10+43*i+off,v); heroes[43*i+off]=v
def lead(no):
    o=[no]+[x for x in range(1,9) if x!=no]
    for i,v in enumerate(o): poke(0xbd68+i,v); order[i]=v
    # the figures and the walk of the front hero
    sp=0x5b80-2; setr('sp',sp); poke(sp,0xcc); poke(sp+1,0x80); setr('pc',0x8253)
    assert steps(3000000,0x80cc)==0x80cc
    R.set_walk()
def game(seed,passes,hot=True):
    rnd=random.Random(seed); begin(); no=rnd.randint(1,8); lead(no)
    n=rnd.choice(list(RM)) if seed%3 else rnd.choice([1,7,9,12,14,16,40,40,40])
    x=rnd.randint(3,RM[n]['width']-4)
    teleport(n,x,rnd)
    d=diff(theirs(),ours())
    if d: return 0,['start']+d,[(n,x,no)],{n},no
    log=[(n,x,no)]; k=0; left=0; rooms={n}; seen=set()
    for i in range(passes):
        if i%10==0 and hot:
            for h in range(8): poke_hero(h,3,0x80); poke_hero(h,4,1)
        if rnd.random()<0.02:
            s=rnd.choice([0,1,2,4,5,6,7,8,11,9,12]); f=order[0]-1; poke_hero(f,28,s); poke_hero(f,29,rnd.choice([0,5,200]))
        if rnd.random()<0.01 and order[0]!=2: poke_hero(order[0]-1,13,9)
        if rnd.random()<0.01: v=rnd.choice([3,0x43,0x83]); poke(0x9147,v); u8('held').value=v
        if not left:
            if foe.x>man.x and u8('foe_on').value: k=rnd.choice([1,1,1,16,17,17,21,9,5,2])
            elif u8('foe_on').value: k=rnd.choice([2,2,2,16,18,18,22,10,6,1])
            else: k=rnd.choice([1,2,9,10,25,26,17,18,16,4,8,8,4])
            left=rnd.randint(1,10)
        left-=1
        r=pass_(k,log); seen.add((peek(0xbbf5),peek(0xbba6),peek(0xbba7),u8('foe_type').value if u8('foe_on').value else 0))
        if r=='end':
            u8('keys').value=k
            R.rules_pass(); ev=u8('event').value
            return i,[] if ev>=3 else [f'the original ended, ours has event {ev}'],log,rooms,no
        rooms.add(peek(0xbb8b))
        if r: return i,[r] if isinstance(r,str) else r,log,rooms,no
    return passes,[],log,rooms,no
