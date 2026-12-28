"""Everything that the menu does: the original by its keys, ours by its functions."""
from walk import *
def orig_until(*bps,n=4000000,dl=None):
    while True:
        pc=steps(n,0x8f85,*bps)
        if pc==0x8f85: dl.append((reg('af')>>8)&255); steps(1); continue
        return pc
def choose(k,dl):
    """in a list: go down to entry k and press fire; ends at the fire test"""
    for t in range(60):
        pc=orig_until(0xafb3,0x937a,0x80cc,0xce10,0x8b77,dl=dl)       # afb3: after the cursor
        if pc!=0xafb3: return pc
        cur=peek(0xc93f)
        if cur==k: setkeys(16)
        elif cur<k: setkeys(4)
        else: setkeys(8)
        steps(1)
        if cur==k:
            # the next loop sees fire
            pc=orig_until(0xafb8,dl=dl) if False else None
            while True:
                pc=orig_until(0xafb8,dl=dl)
                break
            steps(1); up(); return 0
        # one step at a time
    return -1
def game(seed,passes):
    rnd=random.Random(seed); begin(); no=rnd.randint(1,8); lead(no)
    cand=[(t[1],t[2]) for t in ((things[4*i],things[4*i+1],things[4*i+2]) for i in range(79)) if t[1] in RM]
    n,x=rnd.choice(cand); x=max(3,min(x,RM[n]['width']-3)); teleport(n,x,rnd)
    log=[(n,x,no)]; acts=[]
    def result(name,dl):
        d=diff(theirs(),ours()); acts.append(name)
        if I('dice_at').value!=len(dl): d.append(f'dice {len(dl)} ours {I("dice_at").value}')
        return d
    for r in range(passes):
        # things and health to work with
        for h in range(8):
            v=rnd.choice([40,60,200]); poke_hero(h,3,v); poke_hero(h,4,0)
        if rnd.random()<.4:
            i=rnd.randrange(0,79); w=rnd.choice([0xf0+order[0],n]); idd=rnd.choice([1,2,9,11,14,15,16,0x2d,0x2f,0x30,0x31,0x32,0x33,0x34,0x35,0x36,5,0x46,0x99])
            if heroes[43*(order[0]-1)+14]<9 or w==n:
                for o,v in ((0,idd),(1,w),(2,man.x)): poke(0xb9d1+4*i+o,v); things[4*i+o]=v
                if w!=n: poke_hero(order[0]-1,14,heroes[43*(order[0]-1)+14]+1)
        if rnd.random()<.3:
            for a,k in ((0xcc2c,'staff'),(0xcc2d,'magius')): v=rnd.choice([0,3,30,120]); poke(a,v); u8(k).value=v
        if rnd.random()<.3:
            v=rnd.choice([0xe1,0xf0+order[0],0xf0+order[1],n,0xf7]); poke(0xbb0e,v); things[79*4+1]=v
        if rnd.random()<.2:
            f=rnd.randrange(1,8); k=order[f]-1
            if heroes[43*k]<0x10:
                poke_hero(k,0,(k+1)|0x40)
                for o,v in ((0,n),(1,man.x+rnd.randint(0,3))): poke(0xbb3a+4*(k+1)+o,v); things[4*(91+k)+1+o]=v
        what=rnd.choice([1,2,3,4,5,6,7]); dl=[]
        setr('pc',0xaf45); up()
        if choose(what,dl)!=0: return r,['menu not reached %x'%reg('pc')],log+acts,{n},no
        lst=(C.c_ubyte*12)(); name=str(what); did=[]
        I('dice_n').value=0; I('dice_at').value=0
        u8('restart').value=0; u8('event').value=0
        if what==1:
            a,b_=rnd.randint(1,8),rnd.randint(1,8)
            # the faces: put the cursor there
            orig_until(0xafd5,dl=dl); poke(0xcd64,a); setkeys(16); orig_until(0xafed-3 if False else 0xaffa,dl=dl); steps(1)
            orig_until(0xaffd,dl=dl); poke(0xcd64,b_); setkeys(16); orig_until(0xaf45,dl=dl); up(); R.menu_swap(a-1,b_-1); name+=f' {a},{b_}'
        elif what in(2,3):
            ok=(R.mage_ready() if what==2 else R.staff_ready())&255
            if not ok:
                if orig_until(0x937a,0xafab,dl=dl)!=0x937a: return r,['ours refuses'],acts,{n},no
            else:
                top=8 if what==2 else ok; k=rnd.randint(1,top); name+=f' spell {k}'
                if choose(k,dl)!=0: return r,[f'spell list {k}: {hex(reg("pc"))}'],acts,{n},no
                did.append((R.mage_spell if what==2 else R.staff_spell,k))
        else:
            cnt=(R.things_here(lst) if what==5 else R.things_mine(lst))&255
            if orig_until(0xafab,0x937a,dl=dl)==0x937a: return r,['orig refuses list'],acts,{n},no
            theirs_n=peek({4:0xcbe4,5:0xcbea,6:0xcc25,7:0xcc2b}[what])-1
            if theirs_n!=cnt: return r,[f'list {name}: orig {theirs_n} ours {cnt}'],log+acts,{n},no
            k=rnd.randint(1,cnt+1)
            if cnt: k=min(k,cnt)
            if choose(k,dl)!=0: return r,['list'],acts,{n},no
            if cnt:
                name+=f' {k}: {things[4*lst[k-1]]:02x}'
                if what==6:
                    pl=rnd.randint(1,8); orig_until(0xb6e3,dl=dl); poke(0xcd64,pl); setkeys(16); name+=f' to {pl}'
                    did.append((lambda i:R.thing_give(i,pl-1),lst[k-1]))
                else: did.append(({4:R.thing_use,5:R.thing_take,7:R.thing_drop}[what],lst[k-1]))
        end=0
        for t in range(6):
            pc=orig_until(0xaf45,0x937a,0xcdf1,0x809e,dl=dl)
            if pc==0x937a: setkeys(16); orig_until(0x9389,dl=dl); up(); continue
            break
        up()
        for i,v in enumerate(dl): dice[i]=v
        I('dice_n').value=len(dl)
        for f,a in did: f(a)
        if pc==0xcdf1:
            return r,[] if u8('event').value==4 else ['disks'],acts,{n},no
        if heroes[43*(order[0]-1)]&0xf0: return r,[],acts,{n},no
        d=result(name,dl)
        if d: return r,d,log+acts[-3:],{n},no
    return passes,[],log+acts,{n},no
