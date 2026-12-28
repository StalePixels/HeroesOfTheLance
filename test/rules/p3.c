#include <string.h>
#include <stdlib.h>
/* A ZX Spectrum +3 for the comparison: memory, ports, the disk controller and the
 * sound registers, round the Z80 core of https://github.com/superzazu/z80. */
#include "z80.c"
uint8_t rom[4][16384], ram[8][16384], keys[8], kemp;
uint8_t p7, p1, border, ay[16], aysel; static z80 c;
uint8_t *rd[4], *wr[4]; static uint8_t sink[16384];
unsigned long frames; long fcyc; 
uint8_t dsk[300000]; int dsklen; int fdclog; FILE*lg;
long spk_n; uint32_t spk[2000000]; int spk_on; /* cycle<<1|level */
long ay_n; struct{uint32_t f;uint8_t r,v;} aylog[200000]; int ay_on;
/* write watch / exec trace */
uint8_t xmap[65536]; int xon; uint8_t rmap[8][16384], wmap[8][16384]; int mon;
int bp[16], nbp, hit;
static void mmap3(void){
  if(p1&1){ static const uint8_t m[4][4]={{0,1,2,3},{4,5,6,7},{4,5,6,3},{4,7,6,3}};
    for(int i=0;i<4;i++) rd[i]=wr[i]=ram[m[(p1>>1)&3][i]]; }
  else { rd[0]=rom[((p7>>4)&1)|((p1>>1)&2)]; wr[0]=sink; rd[1]=wr[1]=ram[5]; rd[2]=wr[2]=ram[2]; rd[3]=wr[3]=ram[p7&7]; } }
static uint8_t mrb(void*u,uint16_t a){ if(mon&&rd[a>>14]>=ram[0]&&rd[a>>14]<=ram[7]) rmap[(rd[a>>14]-ram[0])>>14][a&16383]=1; return rd[a>>14][a&16383]; }
static void mwb(void*u,uint16_t a,uint8_t v){ if(mon&&wr[a>>14]>=ram[0]&&wr[a>>14]<=ram[7]) wmap[(wr[a>>14]-ram[0])>>14][a&16383]=1; wr[a>>14][a&16383]=v; }
/* FDC */
static uint8_t cmd[16], res[16], *dp, dbuf[70000]; static int nc, need, nr, ri, dn, di, cyl, seeked, idpos, st3cyl;
static uint8_t *trk(int t){ int o=256; if(t>=dsk[0x30]) return 0; for(int i=0;i<t;i++) o+=dsk[0x34+i]*256; return dsk[0x34+t]?dsk+o:0; }
static uint8_t *secp(uint8_t*t,int k){ uint8_t*p=t+256; for(int i=0;i<k;i++) p+=t[0x18+8*i+6]|t[0x18+8*i+7]<<8; return p; }
static void result7(int s0,int s1,int s2,int C,int H,int R,int N){ res[0]=s0;res[1]=s1;res[2]=s2;res[3]=C;res[4]=H;res[5]=R;res[6]=N;nr=7;ri=0; }
static void exec(void){
  int op=cmd[0]&31; if(fdclog){ fprintf(stderr,"FDC pc=%04x cyl=%d:",c.pc,cyl); for(int i=0;i<nc;i++) fprintf(stderr," %02x",cmd[i]); fprintf(stderr,"\n"); }
  nc=0; dn=di=0;
  uint8_t*t=trk(cyl);
  switch(op){
  case 3: break;
  case 4: res[0]=0x20|(cmd[1]&7)|(cyl==0?0x10:0)|0x40; nr=1; ri=0; break;
  case 7: cyl=0; seeked=1; break;
  case 15: cyl=cmd[2]; seeked=1; break;
  case 8: if(seeked){ res[0]=0x20; res[1]=cyl; nr=2; seeked=0; } else { res[0]=0x80; nr=1; } ri=0; break;
  case 10: if(!t||!t[0x15]){ result7(0x40,1,0,0,0,0,0); break; } idpos%=t[0x15]; { uint8_t*s=t+0x18+8*idpos++; result7(0,0,0,s[0],s[1],s[2],s[3]); } break;
  case 6: case 12: { int R=cmd[4],s0=0x40,s1=0x80,s2=0,C=cmd[2]; 
    for(;;){ int k,f=-1; if(t) for(k=0;k<t[0x15];k++){ uint8_t*s=t+0x18+8*k; if(s[2]==R&&s[0]==C&&s[3]==cmd[5]){f=k;break;} }
      if(f<0){ s1=4; if(t&&t[0x15]&&t[0x18]!=C) s2=0x10; break; }
      uint8_t*s=t+0x18+8*f; int l=s[6]|s[7]<<8; int del=(s[5]&0x40)!=0; int want=(op==12);
      if(del!=want&&(cmd[0]&0x20)){ if(R==cmd[6]) break; R++; continue; }
      int nl=cmd[5]?128<<cmd[5]:cmd[8]; for(int i=0;i<nl;i++) dbuf[dn++]=l?secp(t,f)[i%l]:0;
      if(del!=want) s2|=0x40;
      if((s[4]&0x20)||(s[5]&0x20)){ s1=s[4]&0x25; s2|=s[5]&0x21; break; }
      if(del!=want){ if(R==cmd[6]) break; s1=0; s0=0; break; }
      if(R==cmd[6]) break; R++; }
    result7(s0,s1,s2,C,cmd[3],R,cmd[5]); } break;
  case 2: { if(t) for(int k=0;k<t[0x15]&&k<cmd[6];k++){ int nl=128<<cmd[5]; int l=t[0x18+8*k+6]|t[0x18+8*k+7]<<8; for(int i=0;i<nl;i++) dbuf[dn++]=secp(t,k)[i%l]; } result7(0x40,0x80,0,cmd[2],cmd[3],cmd[4],cmd[5]); } break;
  default: res[0]=0x80; nr=1; ri=0; }
}
static int ilen(int op){ switch(op&31){case 3:return 3;case 4:return 2;case 7:return 2;case 15:return 3;case 8:return 1;case 10:return 2;case 2:case 6:case 12:case 5:case 9:return 9;case 13:return 6;} return 1; }
static uint8_t fstat(void){ if(di<dn) return 0xF0; if(nr) return 0xD0; return 0x80|(nc?0x10:0); }
static uint8_t frd(void){ if(di<dn) return dbuf[di++]; if(nr){ uint8_t v=res[ri++]; if(ri>=nr) nr=0; return v; } return 0xFF; }
static void fwr(uint8_t v){ if(di<dn||nr) return; cmd[nc++]=v; if(nc>=ilen(cmd[0])) exec(); }
static uint8_t rawb(uint16_t a){ return rd[a>>14][a&16383]; }
static uint8_t pin(z80*z,uint8_t lo){ uint16_t p=lo|((rawb(z->pc-2)==0xDB)?z->a:z->b)<<8;
  if(!(p&1)){ uint8_t v=0xBF; for(int i=0;i<8;i++) if(!(p&(0x100<<i))) v&=~keys[i]; return v; }
  if((p&0xF002)==0x2000) return fstat();
  if((p&0xF002)==0x3000) return frd();
  if((p&0xC002)==0xC000) return ay[aysel&15];
  if((p&0xE0)==0) return kemp;
  return 0xFF; }
static void pout(z80*z,uint8_t lo,uint8_t v){ uint16_t p=lo|((rawb(z->pc-2)==0xD3)?z->a:z->b)<<8;
  if(!(p&1)){ if(spk_on&&((border^v)&0x18)&&spk_n<2000000) spk[spk_n++]=((uint32_t)(z->cyc)<<1)|((v>>4)&1); border=v; }
  if((p&0xC002)==0x4000){ if(!(p7&0x20)){ p7=v; mmap3(); } }
  else if((p&0xF002)==0x1000){ if(!(p7&0x20)){ p1=v; mmap3(); } }
  else if((p&0xF002)==0x3000) fwr(v);
  else if((p&0xC002)==0xC000) aysel=v;
  else if((p&0xC002)==0x8000){ ay[aysel&15]=v; if(ay_on&&ay_n<200000){ aylog[ay_n].f=frames; aylog[ay_n].r=aysel&15; aylog[ay_n++].v=v; } } }
void p3_reset(void){ z80_init(&c); c.read_byte=mrb;c.write_byte=mwb;c.port_in=pin;c.port_out=pout; p7=p1=0; memset(ram,0,sizeof ram); memset(keys,0,8); kemp=0; mmap3(); fcyc=0; frames=0; nc=nr=dn=di=cyl=seeked=0; }
/* run up to n frames; stop at a breakpoint: returns its pc, else -1 */
int p3_run(long n){ hit=-1; while(n>0){ unsigned long b=c.cyc; 
   if(xon) xmap[c.pc]=1;
   z80_step(&c); fcyc+=c.cyc-b; 
   if(fcyc>=70908){ fcyc-=70908; frames++; n--; if(c.iff1) z80_gen_int(&c,0xFF); }
   for(int i=0;i<nbp;i++) if(bp[i]==c.pc){ hit=c.pc; return hit; } }
  return -1; }
int p3_steps(long n){ while(n--){ unsigned long b=c.cyc; if(xon) xmap[c.pc]=1; z80_step(&c); fcyc+=c.cyc-b; if(fcyc>=70908){ fcyc-=70908; frames++; if(c.iff1) z80_gen_int(&c,0xFF);} for(int i=0;i<nbp;i++) if(bp[i]==c.pc) return c.pc; } return -1; }
uint8_t p3_peek(int a){ return rawb(a); } void p3_poke(int a,int v){ wr[(a>>14)&3][a&16383]=v; }
long p3_reg(const char*n){ if(!strcmp(n,"pc"))return c.pc; if(!strcmp(n,"sp"))return c.sp; if(!strcmp(n,"af"))return c.a<<8; if(!strcmp(n,"bc"))return c.b<<8|c.c; if(!strcmp(n,"de"))return c.d<<8|c.e; if(!strcmp(n,"hl"))return c.h<<8|c.l; if(!strcmp(n,"ix"))return c.ix; if(!strcmp(n,"iy"))return c.iy; if(!strcmp(n,"cyc"))return c.cyc; if(!strcmp(n,"i"))return c.i; if(!strcmp(n,"im"))return c.interrupt_mode; if(!strcmp(n,"iff"))return c.iff1; return -1; }
void p3_set(const char*n,int v){ if(!strcmp(n,"pc"))c.pc=v; if(!strcmp(n,"sp"))c.sp=v; if(!strcmp(n,"a"))c.a=v; if(!strcmp(n,"bc")){c.b=v>>8;c.c=v;} if(!strcmp(n,"de")){c.d=v>>8;c.e=v;} if(!strcmp(n,"hl")){c.h=v>>8;c.l=v;} if(!strcmp(n,"ix"))c.ix=v; if(!strcmp(n,"iy"))c.iy=v; if(!strcmp(n,"iff"))c.iff1=c.iff2=v; }
/* save / load the whole machine */
long p3_statesize(void){ return sizeof c+sizeof ram+16; }
void p3_save(uint8_t*o){ memcpy(o,&c,sizeof c); o+=sizeof c; memcpy(o,ram,sizeof ram); o+=sizeof ram; o[0]=p7;o[1]=p1;o[2]=border;o[3]=cyl; memcpy(o+4,&fcyc,8); }
void p3_load(uint8_t*o){ memcpy(&c,o,sizeof c); c.read_byte=mrb;c.write_byte=mwb;c.port_in=pin;c.port_out=pout; o+=sizeof c; memcpy(ram,o,sizeof ram); o+=sizeof ram; p7=o[0];p1=o[1];border=o[2];cyl=o[3]; memcpy(&fcyc,o+4,8); nc=nr=dn=di=0; mmap3(); }
