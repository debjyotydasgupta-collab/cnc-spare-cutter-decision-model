"""Render six separate charts plus an A4 reading copy from the Phase 5 score table."""
import argparse, csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
from matplotlib.transforms import Bbox
from matplotlib.ticker import PercentFormatter
import numpy as np

PROJECT_ROOT=Path(__file__).resolve().parent.parent.parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--scores', type=Path, default=PROJECT_ROOT/'results'/'tables'/'sensitivity_results.csv')
parser.add_argument('--out', type=Path, default=PROJECT_ROOT/'results'/'figures'/'phase6')
args=parser.parse_args()
out=args.out
out.mkdir(exist_ok=True,parents=True)
with args.scores.open(encoding='utf-8-sig',newline='') as fp:
    raw=list(csv.DictReader(fp))
D={(int(z['horizon']),int(z['first_review_cycle']),int(z['shortage_to_unused_ratio']),z['model']):z for z in raw}
scens=sorted({k[:3] for k in D})
if len(D)!=765 or len(raw)!=765 or len(scens)!=85: raise ValueError('Expected 85 complete scenarios and nine unique policies.')
def val(key,m,field='total_penalty'):
    return float(D[(*key,m)][field])
def diff(key,a='setup_both',b='setup',field='total_penalty'):
    return val(key,a,field)-val(key,b,field)
def series(h,r,m,field):
    return np.array([val((h,s,r),m,field) for s in range(1,h+1)])
def signed(v):
    return ('+' if v>0 else '')+str(int(v)).replace('-','−')
ratios=[2,5,10,20,50]
ink='#142F42'; blue='#2A5882'; teal='#006C61'; rust='#AB492A'
gold='#D49C44'; grey='#4F6270'; muted='#D5DFE5'; grid='#D6E1E5'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.labelsize':9,
    'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
    'axes.spines.bottom':False,'axes.edgecolor':ink,'text.color':ink,'axes.labelcolor':ink,
    'xtick.color':grey,'ytick.color':grey,'xtick.labelsize':8.6,'ytick.labelsize':8.6,
    'xtick.major.size':0,'ytick.major.size':0,'axes.titleweight':'bold',
    'pdf.fonttype':42,'ps.fonttype':42,'savefig.facecolor':'white','axes.axisbelow':True})
W=595.28; H=841.89
def page(num,sec,title,deck):
    f=plt.figure(figsize=(W/72,H/72),dpi=105)
    def text(x,y,string,sz=9,col=ink,bold=False,ha='left',font='DejaVu Sans'):
        return f.text(x/W,1-y/H,string,va='baseline',size=sz,ha=ha,color=col,
                      weight='bold' if bold else 'normal',family=font,linespacing=1.42)
    def rect(x,y,w,h,col):
        f.add_artist(Rectangle((x/W,1-(y+h)/H),w/W,h/H,transform=f.transFigure,fc=col,ec='none'))
    def axes(x,y,w,h):
        return f.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    f.t=text;f.rect=rect;f.ax=axes
    rect(38,28,18,3,teal)
    text(65,33,'AVEN    /    CNC MILLING     •     M7',8,teal,True)
    text(W-38,33,sec.upper(),8,grey,True,'right')
    rect(38,46,W-76,.8,muted)
    text(38,78,title,19,ink,True,font='DejaVu Serif')
    text(38,101,deck,9.7,grey)
    rect(38,793,W-76,.8,muted)
    text(38,813,'Source   •   Phase 5 sensitivity results     /     13 cutter histories     /     Simulated penalties',7.7,grey)
    text(W-38,813,f'{num}   /   3',8,teal,True,'right')
    return f
def panel(f,y,n,title,subtitle):
    f.t(38,y,f'{n:02}',10,teal,True)
    f.t(64,y,title,11.4,ink,True)
    f.t(38,y+19,subtitle,8.9,grey)
def key(f,y,x,txt,col):
    f.rect(x,y-7,8,8,col); f.t(x+13,y,txt,8.5,ink)
def export(f,files):
    pdf.savefig(f)
    for (name,top,bottom) in files:
        area=Bbox.from_extents(29/72,(H-bottom)/72,(W-29)/72,(H-top)/72)
        for ext in ['pdf','png']:
            f.savefig(out/(name+'.'+ext),dpi=600,bbox_inches=area,pad_inches=0)
    plt.close(f)
def pads(ax):
    ax.grid(axis='y',color=grid,lw=.6)
def twin(a,b,x,y1,y2,l1,l2):
    for ax,ys in ((a,y1),(b,y2)):
        pads(ax)
        for i,(y,style) in enumerate(zip(ys,[('o-',blue),('s--',teal)])):
            ax.plot(x,y,style[0],color=style[1],mec=style[1],mfc=('white' if i==0 else style[1]),
                    lw=1.45,ms=(7 if i==0 else 3.5),mew=(1.1 if i==0 else .7))
    for ax,title in [(a,l1),(b,l2)]:
        ax.set_title(title,fontsize=9.3,loc='left',pad=8)
def textfoot(f,y,body):
    f.rect(38,y-15,2.4,36,teal)
    f.t(48,y,body,9,ink)

pdf=PdfPages(out/'M7_Phase6_Figures.pdf',metadata={'Title':'Spare cutter decisions across 85 planning scenarios','Author':'M7 analysis'})
f=page(1,'Policy comparison','What did the spindle signals add?',
       'Current alone matched the combined model on all 198 decisions in the main scenario.')
panel(f,145,1,'Where the five-cycle penalty comes from',
      'First review after cycle 1. Each unused reservation costs one point and each missed failure costs ten.')
key(f,191,38,'Unused reservation points',blue); key(f,191,212,'Missed failure points',rust)
m=['setup','setup_vibration','setup_current','setup_both']
a=f.ax(181,208,347,142)
v=np.array([val((5,1,10),k,'unused_reservations') for k in m])
w=np.array([10*val((5,1,10),k,'missed_failures') for k in m])
a.set(xlim=(0,100),ylim=(3.5,-.5),xticks=range(0,101,20))
a.set_yticks(range(4),['Setup','Setup + vibration','Setup + current','Setup + both signals'])
a.tick_params(axis='y',pad=10,labelcolor=ink)
a.grid(axis='x',color=grid,lw=.6)
a.barh(range(4),v,.62,color=blue);a.barh(range(4),w,.62,left=v,color=rust)
for i,(u,t) in enumerate(zip(v,w)):
    for p,z in [(u/2,u),(u+t/2,t)]:
        a.text(p,i,str(int(z)),va='center',ha='center',color='white',size=9,weight='bold')
    a.text(u+t+1.6,i,str(int(u+t)),va='center',size=9.7,weight='bold')
a.set_xlabel('Total simulated penalty (points)',labelpad=6)
f.rect(38,408,W-76,.7,muted)
panel(f,439,2,'How often each model lowered the penalty',
      'Each row compares 85 matched scenarios. The last row isolates the effect of adding vibration to current.')
key(f,485,38,'Lower penalty',teal);key(f,485,160,'Same penalty',muted);key(f,485,281,'Higher penalty',rust)
a=f.ax(183,503,368,144)
a.set(xlim=(0,85),ylim=(3.5,-.5))
a.set_yticks(range(4),['Current vs setup','Vibration vs setup','Both vs setup','Both vs current'])
a.set_xticks([]);a.tick_params(axis='y',pad=10,labelcolor=ink)
for j,(left,right) in enumerate([('setup_current','setup'),('setup_vibration','setup'),('setup_both','setup'),('setup_both','setup_current')]):
    z=np.array([diff(k,left,right) for k in scens])
    off=0
    for v,col in zip([(z<0).sum(),(z==0).sum(),(z>0).sum()],[teal,muted,rust]):
        a.barh(j,v,height=.65,left=off,color=col)
        a.text(off+v/2,j,str(v),ha='center',va='center',weight='bold',fontsize=8.8,color=ink if col==muted else 'white')
        off+=v
f.t(38,670,'The setup model uses cutter age, tool and cutting settings, and workpiece hardness. Each signal model',8.6,grey)
f.t(38,683,'retains those inputs. “Both” adds spindle current and vibration. A tie refers to equal total penalty.',8.6,grey)
textfoot(f,736,'These 85 scenarios reuse 13 cutter histories. Ten-cycle schedules account for 50 scenarios, five-cycle\nschedules for 25 and two-cycle schedules for 10. The counts describe this grid of planning choices.')
export(f,[('Fig1_penalty_components',124,394),('Fig2_signal_comparisons',418,697)])

f=page(2,'Sensitivity to timing','When does the decision change?',
       'At a miss penalty of ten, the combined model beat setup at all five starts of a five-cycle schedule.')
panel(f,142,3,'Change in penalty when both signals are added to setup',
      'Each cell shows combined minus setup points. Columns give the first review cycle within each interval.')
key(f,186,38,'Lower with signals','#8DCDBF');key(f,186,178,'Same','#E7ECF0');key(f,186,267,'Higher with signals','#F0BCA2')
step=26.3
x=89
for h in [2,5,10]:
    width=step*h
    f.t(x+width/2,212,f'{h} cycles',8.7,ink,True,'center')
    for s in range(1,h+1):
        f.t(x+(s-.5)*step,228,str(s),8,grey,False,'center')
        for ri,r in enumerate(ratios):
            v=diff((h,s,r));y=234+ri*25
            col='#8DCDBF' if v<0 else '#F0BCA2' if v>0 else '#E7ECF0'
            f.rect(x+(s-1)*step,y,step-1.15,23.8,col)
            f.t(x+(s-.5)*step-.6,y+15,signed(v),7.65,ink,True,'center')
    x+=width+10
f.t(60,228,'r',8.5,ink,True,'center')
for i,r in enumerate(ratios):f.t(60,249+25*i,str(r),8.5,ink,True,'center')
f.t(38,378,'r is the penalty for a missed failure. Colour shows direction only. Read each comparison within its own schedule.',8.35,grey)
f.rect(38,404,W-76,.7,muted)
panel(f,435,4,'Forecast error and decision penalty can move in opposite directions',
      'Ten-cycle interval, r = 10. Differences are combined minus setup. Negative values favour the combined model.')
x=np.arange(1,11)
for j,(field,ttl) in enumerate([('brier','Change in Brier score'),('total_penalty','Change in penalty (points)')]):
    a=f.ax(79+j*258,508,213,130)
    vals=np.array([diff((10,i,10),field=field) for i in x])
    a.set_title(ttl,fontsize=9.4,loc='left',pad=9)
    pads(a)
    a.bar(x,vals,width=.68,color=[rust if t>0 else teal for t in vals])
    a.axhline(0,color=ink,lw=.85)
    a.set_xticks(x);a.set_xlim(.35,10.65);a.set_xlabel('First review cycle',labelpad=7)
    if j==0:
        a.set_ylim(-.02,.002);a.set_yticks([-.02,-.015,-.01,-.005,0],['−0.020','−0.015','−0.010','−0.005','0'])
    else:
        a.set_ylim(-14,12);a.set_yticks([-10,-5,0,5,10])
        for k,v in zip(x,vals):
            a.text(k,v+(.6 if v>0 else -.6),signed(v),ha='center',va='bottom' if v>0 else 'top',fontsize=7.5,weight='bold')
f.t(38,699,'Brier score is the mean squared error of estimated failure probabilities. It improved at all ten starts, yet the',8.65,grey)
f.t(38,712,'decision penalty rose at starts 1–6. At start 1, one extra miss (+10) outweighed three fewer unused blocks (−3).',8.65,grey)
textfoot(f,752,'The same 13 failures appear in every schedule. Changing the first review changes which information\nis available before failure. It also changes the number of blocks scored.')
export(f,[('Fig3_timing_sensitivity',120,390),('Fig4_error_and_penalty',413,727)])

f=page(3,'Decision rule','How does the miss penalty affect decisions?',
       'A larger miss penalty lowers the risk threshold for reserving a spare. Coverage can still plateau.')
panel(f,142,5,'Reservation threshold and expected loss',
      'Let p be the probability of failure in the next block. Reserve when 1 − p ≤ r × p. At equality, reserve.')
a=f.ax(78,218,206,130)
a.set_title('A    Threshold by miss penalty',fontsize=9.5,loc='left',pad=9)
xx=np.geomspace(2,50,200)
a.plot(xx,1/(1+xx),lw=1.4,color=blue)
a.set_xscale('log');a.set(ylim=(0,.41),xlim=(1.72,65));a.set_xticks(ratios,list(map(str,ratios)))
a.minorticks_off();a.set_yticks([0,.1,.2,.3,.4]);a.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
a.set_xlabel('Miss penalty r (log scale)',labelpad=6)
pads(a)
for x in ratios:
    y=1/(1+x)
    a.plot(x,y,'o',ms=5,color=teal)
    a.annotate(f'{y:.2%}',(x,y),xytext=({2:10,5:9,10:7,20:6,50:0}[x],8),textcoords='offset points',ha='center',fontsize=7.5,weight='bold')
a=f.ax(342,218,205,130)
a.set_title('B    Expected points at r = 10',fontsize=9.5,loc='left',pad=9)
xx=np.linspace(0,.2,101)
pads(a)
a.plot(xx,1-xx,color=blue,lw=1.75)
a.plot(xx,10*xx,color=rust,lw=1.75,ls='--')
a.set(xlim=(0,.2),ylim=(0,2.1),yticks=[0,.5,1,1.5,2])
a.set_xticks([0,.05,.1,.15,.2]);a.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
a.tick_params(axis='x',pad=7)
a.tick_params(axis='y',pad=6)
a.set_xlabel('Predicted failure probability',labelpad=6)
a.vlines(1/11,0,10/11,color=grey,linestyle=':',lw=1)
a.plot(1/11,10/11,'o',ms=5.3,color=ink)
a.annotate('9.09%',xy=(1/11,10/11),xytext=(.039,1.44),arrowprops={'arrowstyle':'-','color':grey,'lw':.7},size=8.4,weight='bold')
a.text(.120,1.76,'Leave',color=rust,size=8.3,weight='bold')
a.text(.127,.53,'Reserve',color=blue,size=8.3,weight='bold')
f.rect(38,407,W-76,.7,muted)
panel(f,436,6,'Unused reservations and missed failures',
      'Five-cycle blocks starting after cycle 1. Each model has 198 decisions and 13 failures at every penalty ratio.')
a=f.ax(73,528,210,122);b=f.ax(338,528,210,122)
x=np.arange(5)
curves=lambda field:[[val((5,1,r),m,field) for r in ratios] for m in ['setup','setup_both']]
twin(a,b,x,curves('unused_reservations'),curves('missed_failures'),'A    Unused reservations','B    Missed failures')
a.set(ylim=(0,92),yticks=[0,20,40,60,80]);b.set(ylim=(0,11),yticks=[0,2,4,6,8,10])
for ax in [a,b]:
    ax.set_xlim(-.23,4.23);ax.set_xticks(x,list(map(str,ratios)));ax.set_xlabel('Miss penalty r',labelpad=7)
a.legend(['Setup','Setup + both signals'],frameon=False,ncols=2,loc='lower left',bbox_to_anchor=(-.15,1.26),fontsize=8.6,borderaxespad=0)
f.t(38,705,'For the combined model, moving from r = 10 to r = 20 raised unused reservations from 36 to 54 while missed',8.6,grey)
f.t(38,718,'failures stayed at four. A higher penalty can trigger additional reservations without covering another failure.',8.6,grey)
textfoot(f,753,'The penalty ratio is a planning assumption. The experiment measures points in a simulated allocation\ndecision. Estimating financial savings would require shop-floor costs and reservation durations.')
export(f,[('Fig5_threshold_rule',120,395),('Fig6_reservation_tradeoff',415,732)])
pdf.close()
print('Wrote figures to',out)
