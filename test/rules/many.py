"""many.py FIRST LAST PASSES [walk or menu]: a game for each seed, each in a process of its own."""
import sys,subprocess,os,re
from concurrent.futures import ThreadPoolExecutor
a,b,p=map(int,sys.argv[1:4]); show=8; mod=sys.argv[4] if len(sys.argv)>4 else 'walk'
code='''import sys,signal;sys.path.insert(0,"test/rules")
import %s as m
s=int(sys.argv[1]); signal.setitimer(signal.ITIMER_REAL,8)
i,d,log,rooms,no=m.game(s,int(sys.argv[2]))
print("R",i,sorted(rooms)); 
if d: print("seed",s,"start",log[0],"pass",i,d,"\\n   ",log[-3:])
'''%mod
def one(s):
    r=subprocess.run([sys.executable,'-B','-c',code,str(s),str(p)],capture_output=True,text=True)
    return s,r.returncode,r.stdout,r.stderr[-300:]
ok=bad=tot=0;rooms=set();shown=0
with ThreadPoolExecutor(8) as ex:
    for s,rc,o,e in ex.map(one,range(a,b)):
        m=re.match(r'R (\d+) \[(.*?)\]',o)
        if m: tot+=int(m[1]); rooms|=set(m[2].split(', '))
        if m and 'seed' not in o: ok+=1
        else:
            bad+=1
            if shown<show: shown+=1; print(o.split('\n',1)[1].strip()[:900] if m else f'seed {s} rc {rc} {e}')
print('ok',ok,'bad',bad,'passes',tot,'rooms',len(rooms))
sys.exit(bad>0)
