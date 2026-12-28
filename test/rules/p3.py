"""The +3 of p3.c, for Python."""
import ctypes as C, os
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.dirname(os.path.dirname(H)); B=R+'/build/rules'
L=C.CDLL(B+'/p3.so'); L.p3_reg.restype=C.c_long; L.p3_statesize.restype=C.c_long
L.p3_run.argtypes=[C.c_long]; L.p3_steps.argtypes=[C.c_long]
ram=((C.c_ubyte*16384)*8).in_dll(L,'ram'); rom=((C.c_ubyte*16384)*4).in_dll(L,'rom'); keys=(C.c_ubyte*8).in_dll(L,'keys')
def ival(n): return C.c_int.in_dll(L,n)
def bval(n): return C.c_ubyte.in_dll(L,n)
for i in range(4): C.memmove(rom[i],open(f"{os.environ['PLUS3_ROMS']}/plus3-{i}.rom",'rb').read(),16384)
D=open(R+'/original/Heroes Of The Lance.dsk','rb').read()
C.memmove((C.c_ubyte*300000).in_dll(L,'dsk'),D,len(D))
def reset(): L.p3_reset()
def run(n=1,*bps):
    b=(C.c_int*16).in_dll(L,'bp')
    for i,x in enumerate(bps): b[i]=x
    ival('nbp').value=len(bps); return L.p3_run(n)
def steps(n,*bps):
    b=(C.c_int*16).in_dll(L,'bp')
    for i,x in enumerate(bps): b[i]=x
    ival('nbp').value=len(bps); return L.p3_steps(n)
def reg(n): return L.p3_reg(n.encode())
def setr(n,v): L.p3_set(n.encode(),v)
def peek(a,n=None): return L.p3_peek(a)&255 if n is None else bytes(L.p3_peek((a+i)&65535)&255 for i in range(n))
def poke(a,v): L.p3_poke(a,v)
def save(): b=(C.c_ubyte*L.p3_statesize())(); L.p3_save(b); return b
def load(b): L.p3_load(b)
def bank(n): return bytes(ram[n])
K={}
for r,row in enumerate(['^ZXCV','ASDFG','QWERT','12345','09876','POIUY','\nLKJH',' $MNB']):
    for b,ch in enumerate(row): K[ch]=(r,1<<b)
def down(ch): r,b=K[ch]; keys[r]|=b
def up(ch=None):
    if ch is None:
        for i in range(8): keys[i]=0
    else: r,b=K[ch]; keys[r]&=~b&255
def tap(ch,on=5,off=5): down(ch); run(on); up(ch); run(off)
PAL=[(0,0,0),(0,0,205),(205,0,0),(205,0,205),(0,205,0),(0,205,205),(205,205,0),(205,205,205),(0,0,0),(0,0,255),(255,0,0),(255,0,255),(0,255,0),(0,255,255),(255,255,0),(255,255,255)]
def scr(m=None):
    from PIL import Image
    if m is None: m=bank(7 if bval('p7').value&8 else 5)
    im=Image.new('RGB',(256,192)); p=im.load()
    for y in range(192):
        o=(y&0xC0)<<5|(y&7)<<8|(y&0x38)<<2
        for x in range(32):
            v=m[o+x]; a=m[6144+(y>>3)*32+x]; br=(a>>3)&8
            for k in range(8): p[x*8+k,y]=PAL[(a&7|br) if v&(128>>k) else ((a>>3)&7|br)]
    return im
def sheet(ims,fn,n=4,z=1):
    from PIL import Image
    w,h=ims[0].size; o=Image.new('RGB',(n*(w+4),(len(ims)+n-1)//n*(h+4)),(90,0,90))
    for i,m in enumerate(ims): o.paste(m,(i%n*(w+4),i//n*(h+4)))
    o.resize((o.width*z,o.height*z),0).save(fn)
