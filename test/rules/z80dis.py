R=['b','c','d','e','h','l','(hl)','a'];RP=['bc','de','hl','sp'];RP2=['bc','de','hl','af'];CC=['nz','z','nc','c','po','pe','p','m']
AL=['add','adc','sub','sbc','and','xor','or','cp'];ROT=['rlc','rrc','rl','rr','sla','sra','sll','srl']
def dis(m,a):
    """returns (text,len,flow,target) flow: None,'jp','jr'(cond),'call','ret','end'"""
    s=a; ix=None
    g=lambda k:m[(a+k)&65535]; w=lambda k:g(k)|g(k+1)<<8
    op=g(0); p=0
    if op in(0xdd,0xfd): ix='ix' if op==0xdd else 'iy'; a+=1;p=1; op=g(0)
    d=None
    def r(i,mem=False):
        nonlocal d
        if ix and i==6:
            d=g(1); return '(%s%+d)'%(ix,d-256 if d>127 else d)
        if ix and i in(4,5) and not mem: return ix+'hl'[i-4]
        return R[i]
    hl=ix or 'hl'
    if op==0xcb:
        if ix: dd=g(1); q=g(2); n=3; o='(%s%+d)'%(ix,dd-256 if dd>127 else dd)
        else: q=g(1); n=2; o=R[q&7]
        x=q>>6;y=q>>3&7
        return ((ROT[y]+' '+o) if x==0 else '%s %d,%s'%(['','bit','res','set'][x],y,o),n+p,None,None)
    if op==0xed:
        q=g(1);y=q>>3&7;z=q&7
        if 0x40<=q<0x80:
            if z==0:return('in %s,(c)'%R[y],2,None,None)
            if z==1:return('out (c),%s'%R[y],2,None,None)
            if z==2:return('%s hl,%s'%('adc' if y&1 else 'sbc',RP[y>>1]),2,None,None)
            if z==3:return(('ld %s,(%04x)'%(RP[y>>1],w(2))) if y&1 else 'ld (%04x),%s'%(w(2),RP[y>>1]),4,None,None)
            if z==4:return('neg',2,None,None)
            if z==5:return('reti' if y==1 else 'retn',2,'end',None)
            if z==6:return('im %s'%'0012'[y&3],2,None,None)
            return(['ld i,a','ld r,a','ld a,i','ld a,r','rrd','rld','nop','nop'][y],2,None,None)
        if q>=0xa0 and q<0xc0 and z<4: return(['ld','cp','in','out'][z].replace('out','ot' if y>5 else 'out')+['i','d','ir','dr'][y-4],2,None,None)
        return('db ed,%02x'%q,2,None,None)
    x=op>>6;y=op>>3&7;z=op&7
    def ret(t,n,f=None,tg=None): return(t,n+p+(1 if d is not None else 0),f,tg)
    if x==0:
        if z==0:
            if y==0:return ret('nop',1)
            if y==1:return ret("ex af,af'",1)
            t=(a+2+(g(1)-256 if g(1)>127 else g(1)))&65535
            if y==2:return ret('djnz %04x'%t,2,'jc',t)
            if y==3:return ret('jr %04x'%t,2,'jp',t)
            return ret('jr %s,%04x'%(CC[y-4],t),2,'jc',t)
        if z==1:return ret('add %s,%s'%(hl,[*RP[:2],hl,'sp'][y>>1]),1) if y&1 else ret('ld %s,%04x'%([*RP[:2],hl,'sp'][y>>1],w(1)),3)
        if z==2:
            if y<4:return ret(['ld (bc),a','ld a,(bc)','ld (de),a','ld a,(de)'][y],1)
            return ret(['ld (%04x),'+hl,'ld '+hl+',(%04x)','ld (%04x),a','ld a,(%04x)'][y-4]%w(1),3)
        if z==3:return ret('%s %s'%('dec' if y&1 else 'inc',[*RP[:2],hl,'sp'][y>>1]),1)
        if z==4:return ret('inc '+r(y),1)
        if z==5:return ret('dec '+r(y),1)
        if z==6:o=r(y); return ret('ld %s,%02x'%(o,g(2) if d is not None else g(1)),2)
        return ret(['rlca','rrca','rla','rra','daa','cpl','scf','ccf'][y],1)
    if x==1:
        if op==0x76:return ret('halt',1)
        m1=(y==6 or z==6); return ret('ld %s,%s'%(r(y,m1),r(z,m1)),1)
    if x==2:return ret('%s %s'%(AL[y],r(z)),1)
    if z==0:return ret('ret '+CC[y],1,'rc')
    if z==1:
        if y&1==0:return ret('pop '+[*RP2[:2],hl,'af'][y>>1],1)
        return ret(['ret','exx','jp (%s)'%hl,'ld sp,'+hl][y>>1],1,'end' if y in(1,5) else None)
    if z==2:return ret('jp %s,%04x'%(CC[y],w(1)),3,'jc',w(1))
    if z==3:
        if y==0:return ret('jp %04x'%w(1),3,'jp',w(1))
        if y==2:return ret('out (%02x),a'%g(1),2)
        if y==3:return ret('in a,(%02x)'%g(1),2)
        return ret(['','','','','ex (sp),'+hl,'ex de,hl','di','ei'][y],1)
    if z==4:return ret('call %s,%04x'%(CC[y],w(1)),3,'call',w(1))
    if z==5:
        if y==1:return ret('call %04x'%w(1),3,'call',w(1))
        return ret('push '+[*RP2[:2],hl,'af'][y>>1],1)
    if z==6:return ret('%s %02x'%(AL[y],g(1)),2)
    return ret('rst %02x'%(y*8),1,'call',y*8)
def trace(m,entries,lo,hi):
    seen={};todo=list(entries);xr={}
    while todo:
        a=todo.pop()
        while lo<=a<hi and a not in seen:
            t,n,f,tg=dis(m,a);seen[a]=(t,n)
            if tg is not None: xr.setdefault(tg,[]).append((a,f)); todo.append(tg)
            if f in('jp','end'):break
            a+=n
    return seen,xr
def show(m,seen,xr,lo,hi):
    out=[];a=lo;cur=''
    def fl():
        nonlocal cur
        if cur:out.append(cur);cur=''
    while a<hi:
        if a in seen:
            if a in xr:
                fl();c=[x for x,f in xr[a] if f=='call'];cur='%04x:'%a+(' <'+','.join('%04x'%x for x in c[:6])+('..%d'%len(c) if len(c)>6 else '')+'>' if c else '')
            elif not cur:cur='%04x:'%a
            t,n=seen[a];cur+=' '+t+';'
            if t.split()[0] in('ret','jp','jr','reti') and ',' not in t and t not in ['ret '+c for c in CC]:fl()
            elif len(cur)>170:fl()
            a+=n
        else:
            fl();b=a
            while b<hi and b not in seen:b+=1
            d=bytes(m[a:b]);out.append('%04x-%04x DATA %d: %s'%(a,b-1,b-a,d[:24].hex(' ')+(' ..' if b-a>24 else '')));a=b
    fl();return '\n'.join(out)
