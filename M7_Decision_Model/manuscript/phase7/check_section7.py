"""Build the hand-check log from held-out predictions only. Requires Python 3.9+."""
import argparse
from collections import Counter
import csv
from decimal import Decimal
from pathlib import Path

def verify(ok, message):
    if not ok:
        raise ValueError(message)

def build(predictions, output):
    by_block = {}
    names = ('setup', 'setup_both')
    with predictions.open(encoding='utf-8-sig', newline='') as f:
        for line, x in enumerate(csv.DictReader(f), 2):
            k, h, t, end, source = (int(x[c]) for c in
                ('tool','horizon','review_cycle','failure_cycle','source_cycle'))
            m = x['model']
            if h != 5 or (t-1) % 5 or m not in names:
                continue
            verify(1 <= source <= t < end and 0 <= Decimal(x['probability']) <= 1,
                   ('invalid review',line))
            verify(int(x['actual']) == int(t < end <= t+h), ('event label',line))
            item = by_block.setdefault((k,t), [end,source,{}])
            verify(item[:2] == [end,source] and m not in item[2], ('duplicate or unmatched',line))
            item[2][m] = (x['probability'], line)
    ends = {k: a[0] for (k,t),a in by_block.items()}
    verify(len(ends)==13 and len(by_block)==198, 'Unexpected main schedule')
    verify(set(by_block)=={(k,t) for k,end in ends.items() for t in range(1,end,5)},'Incomplete schedule')
    counts = Counter()
    log = []
    for (k,t),(end,source,models) in sorted(by_block.items()):
        verify(end==ends[k] and set(models)==set(names), ('unpaired forecasts',k,t))
        event = int(end <= t+5)
        counts['events'] += event
        counts['carried'] += int(source<t)
        log.append([k,t,source,end,*[models[m][0] for m in names],*[models[m][1] for m in names]])
        for m in names:
            p = Decimal(models[m][0])
            for r in (10,20):
                reserve = (1+r)*p >= 1
                counts[m,r,'unused'] += int(reserve and not event)
                counts[m,r,'missed'] += int(event and not reserve)
    verify(counts['events']==13 and counts['carried']==5, 'Check event count or carried reviews')
    for k,t in ((8,111),(7,121),(8,101)):
        end,source,models=by_block[k,t]
        p=Decimal(models['setup_both'][0])
        print('Cutter', k, 'review', t, 'T',end, 'p',p,'expected points (reserve, leave at 10, leave at 20)',1-p,10*p,20*p)
    verify(by_block[8,111][0]==116 and by_block[7,121][0]==127,'Check boundary examples')
    verify([(1+r)*Decimal(by_block[8,101][2]['setup_both'][0])>=1 for r in (10,20)]==[False,True], 'Check threshold example')
    for r in (10,20):
        for m in names:
            u,n=counts[m,r,'unused'],counts[m,r,'missed']
            print(m,'r',r,'unused',u,'missed',n,'points',u+r*n)
    output.parent.mkdir(exist_ok=True,parents=True)
    with output.open('w', encoding='utf-8',newline='') as f:
        w=csv.writer(f)
        w.writerow(['tool','review_cycle','source_cycle','failure_cycle','p_setup','p_setup_both',
                    'setup_source_line','both_source_line'])
        w.writerows(log)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('predictions', type=Path, help='Path to data/predictions_all_origins.csv')
    parser.add_argument('--out', type=Path, default=Path('M7_review_log.csv'))
    args=parser.parse_args()
    build(args.predictions, args.out)
