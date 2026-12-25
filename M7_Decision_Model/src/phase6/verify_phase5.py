"""Recalculate each Phase 5 result using saved held-out predictions. Standard library only."""
import csv, itertools, json, math, argparse
from collections import Counter, defaultdict
from pathlib import Path
from fractions import Fraction

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
H = (2, 5, 10)
R = (2, 5, 10, 20, 50)
M = ('age_only','setup','setup_current','setup_vibration','setup_both',
     'historical_life','training_prevalence','always_reserve','never_reserve')


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as fp:
        return list(csv.DictReader(fp))


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def verify(project, csvfile):
    audit = read(project/'data'/'Audit.csv')
    ends = {int(x['tool']):int(x['failure_cycle']) for x in audit if x['status']=='included'}
    times = {}
    for x in audit:
        k = int(x['tool'])
        if k in ends:
            bad = {int(s) for field in ('missing_cycles','duplicate_cycles')
                   for s in x[field].split(';') if s}
            times[k] = set(range(1, ends[k])) - bad
            check(len(times[k]) == int(x['eligible_training_rows']), ('eligible rows', k))
    origins = [(k,t) for k,end in ends.items() for t in range(1,end)]
    check(len(ends)==13 and len(origins)==974, 'Unexpected audit grid')
    counts = {(h,k): (sum(len(v) for i,v in times.items() if i!=k),
                      sum(ends[i]-t<=h for i,v in times.items() if i!=k for t in v))
              for h in H for k in ends}
    forecasts = {}
    for x in read(project/'data'/'predictions_all_origins.csv'):
        k,h,t,s,y,n,z = (int(x[a]) for a in ('tool','horizon','review_cycle','source_cycle',
                                              'actual','training_rows','training_positives'))
        m = x['model']
        key = k,t,h,m
        check(key not in forecasts and m in M[:7], ('key',key))
        check(1<=t<ends[k] and int(x['failure_cycle'])==ends[k],key)
        check(s==max(i for i in times[k] if i<=t) and int(x['carried_forward'])==int(s!=t),key)
        check(y==int(0<ends[k]-t<=h) and counts[h,k]==(n,z),key)
        p = float(x['probability'])
        check(0<=p<=1, key)
        if m=='historical_life':
            other = [T for i,T in ends.items() if i!=k and T>t]
            exact = Fraction(sum(T<=t+h for T in other),len(other)) if other else Fraction(1)
        elif m=='training_prevalence':
            exact = Fraction(z,n)
        else:
            exact = p
        check(float(exact)==p, ('unrounded rate',key))
        check(int(x['reserve_at_ratio_10'])==int(p>=1/11), ('M6 check',key))
        forecasts[key] = exact
    check(len(forecasts)==len(origins)*len(H)*7,'Missing forecast')
    prior = read(project/'data'/'predictions.csv')
    maxdiff = 0
    for x in prior:
        k,t,h = [int(x[f]) for f in ['tool','review_cycle','horizon']]
        p = forecasts[k,t,h,x['model']]
        maxdiff = max(maxdiff,abs(float(p)-float(x['probability'])))
        check(int(x['reserve_at_ratio_10'])==int(float(p)>=1/11), ('prior flag',k,t,h))
    check(maxdiff<1e-13 and len(prior)==5537, 'Phase 4 forecasts changed')
    results={}
    for x in read(csvfile):
        key = int(x['horizon']),int(x['first_review_cycle']),int(x['shortage_to_unused_ratio']),x['model']
        check(key not in results,('Duplicate output',key))
        results[key]=x
    check(len(results)==765,'Incomplete score table')
    changes=Counter()
    swaps=Counter()
    contributions=defaultdict(float)
    changed_ties=[]
    for h in H:
        for s in range(1,h+1):
            rows = [(k,t) for k,T in ends.items() for t in range(s,T,h)]
            y = [int(ends[k]<=t+h) for k,t in rows]
            check(sum(y)==len(ends),'Failure coverage')
            for r in R:
                actions={}
                for m in M:
                    key = h,s,r,m
                    x=results[key]
                    if m in M[:7]:
                        p = [forecasts[k,t,h,m] for k,t in rows]
                        actions[m]=[int(prob>= (Fraction(1,1+r) if isinstance(prob,Fraction) else 1/(1+r))) for prob in p]
                        brier=math.fsum((float(prob)-a)**2 for prob,a in zip(p,y))/len(y)
                    else:
                        actions[m]=[int(m=='always_reserve')]*len(rows)
                        brier=None
                    c=Counter(zip(actions[m],y))
                    fp,fn,tp,tn=c[1,0],c[0,1],c[1,1],c[0,0]
                    vals=dict(threshold=1/(r+1),decisions=len(rows),actual_failures=sum(y),
                              reservations=fp+tp,covered_failures=tp,missed_failures=fn,
                              unused_reservations=fp,correct_nonreservations=tn,
                              total_penalty=fp+r*fn,avg_penalty_per_decision=(fp+r*fn)/len(y),
                              failure_coverage_rate=tp/sum(y),
                              reservation_utilisation_rate=tp/(fp+tp) if fp+tp else None,brier=brier)
                    for field,v in vals.items():
                        check(x[field]=='' if v is None else abs(float(x[field])-v)<1e-12,(key,field,v,x[field]))
                    if h==10 and r==10 and m in ('setup','setup_both'):
                        for prob,a in zip(p,y):
                            contributions[m,a]+=(prob-a)**2
                a,b = 'setup_both','setup_current'
                if results[h,s,r,a]['total_penalty']==results[h,s,r,b]['total_penalty']:
                    diff=sum(i!=j for i,j in zip(actions[a],actions[b]))
                    if diff: changed_ties.append([h,s,r,diff])
                if h==10 and r==10:
                    for (k,t),a0,d,b0 in zip(rows,y,actions['setup'],actions['setup_both']):
                        if a0 and d!=b0:
                            changes[k,b0-d]+=1
                            swaps[k,t]=b0-d
    return dict(eligible_tools=len(ends),forecasts=len(forecasts),prior_rows=len(prior),
                max_prior_probability_difference=maxdiff,checked_results=len(results),
                scenarios=len(results)//len(M),counts_per_horizon=[10,25,50],
                current_vs_both_same_penalty_different_decisions_H_s_r_count=changed_ties,
                failure_action_changes_H10_r10_vs_setup=[
                    dict(tool=k,review=t,change='covered' if v==1 else 'missed') for (k,t),v in sorted(swaps.items())],
                H10_pooled_mean_squared_error_by_outcome={
                    m:{'failure' if a else 'survival': contributions[m,a]/(130 if a else 844)
                       for a in (0,1)} for m in ['setup','setup_both']},
                scope='Decision replay from exported probabilities. No re-fitting. Schedules reuse 13 histories.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',nargs='?',type=Path,default=PROJECT_ROOT,help='Path to M7_Decision_Model')
    parser.add_argument('--scores',type=Path,default=PROJECT_ROOT/'results'/'tables'/'sensitivity_results.csv')
    parser.add_argument('--out',type=Path,default=PROJECT_ROOT/'phase6_verification.json')
    args=parser.parse_args()
    output=json.dumps(verify(args.project,args.scores),indent=2)
    args.out.write_text(output+'\n',encoding='utf-8')
    print(output)
