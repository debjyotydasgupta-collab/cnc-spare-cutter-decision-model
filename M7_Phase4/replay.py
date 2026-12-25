"""M7 • Replay the first-review-at-1 CNC cutter policy from three exported CSVs.

Python 3.10+ standard library. Reads forecasts only. No fitting, threshold
optimisation or estimation from the target tool's future outcomes.
"""
from pathlib import Path
from collections import Counter, defaultdict
from fractions import Fraction
import argparse
import csv
import math

ROOT = Path(__file__).resolve().parent
HORIZONS = (2, 5, 10)
RATIOS = (1, 2, 5, 10, 20, 50)
MODELS = ('age_only', 'setup', 'setup_current', 'setup_vibration',
          'setup_both', 'historical_life', 'training_prevalence')


def check(ok, context):
    if not ok:
        raise ValueError(context)


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def save(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fields or list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def reserve(p, r):
    check(isinstance(r, int) and r > 0, 'Expected positive integer miss penalty')
    check(0 <= p <= 1, 'Invalid probability')
    if isinstance(p, Fraction):
        return int(p.numerator * (1+r) >= p.denominator)
    return int(p >= 1/(1+r))


def outcome(t, h, failure):
    check(t >= 1 and t < failure and h > 0, 'Invalid review')
    return int(t < failure <= t+h)


def loss(d, y, r):
    return d*(1-y) + r*(1-d)*y


def indices(s):
    return set(map(int, s.split(';'))) if s else set()


def inventory(audit):
    # The clock in the audit is nominal. An ambiguous row cannot become a source.
    ends, available = {}, {}
    seen = set()
    for row in audit:
        k, T = int(row['tool']), int(row['failure_cycle'])
        check(k not in seen and T >= 1, 'Invalid or duplicate audit tool')
        seen.add(k)
        check(int(row['source_rows']) == int(row['prefailure_rows'])+1, 'Terminal count')
        check(int(row['remaining_life_inconsistencies']) == 0, 'Inconsistent endpoint')
        check(int(row['incomplete_rows']) == 0, 'Incomplete source data need review')
        bad = indices(row['missing_cycles']) | indices(row['duplicate_cycles'])
        good = set(range(1, T)) - bad
        check(len(good) == int(row['eligible_training_rows']), 'Audit mismatch')
        if row['status'] != 'included':
            check(T == 1 and not good, 'Unexpected exclusion')
            continue
        check(1 in good, 'Missing first observation')
        ends[k], available[k] = T, good
    return ends, available


def historical(ends, held, t, h):
    # Other tools' endpoints are historical training data. Omit the held tool.
    others = [T for k, T in ends.items() if k != held and T > t]
    return (Fraction(sum(T <= t+h for T in others), len(others)) if others
            else Fraction(1, 1))


def load_and_check(predictions, audit):
    ends, avail = inventory(audit)
    training = {}
    expected = set()
    for k, T in ends.items():
        for h in HORIZONS:
            training[k,h] = (
                sum(len(ts) for i,ts in avail.items() if i != k),
                sum(ends[i]-s <= h for i,ts in avail.items() if i != k for s in ts))
            expected.update((k,h,t,m) for t in range(1,T,h) for m in MODELS)
    groups = defaultdict(list)
    for row in predictions:
        k,h,t,s,T,y,cf,n,z,ref = (int(row[a]) for a in (
            'tool','horizon','review_cycle','source_cycle','failure_cycle','actual',
            'carried_forward','training_rows','training_positives','reserve_at_ratio_10'))
        m = row['model']
        key = k,h,t,m
        check(key in expected, f'Duplicate or off-schedule row {key}')
        expected.remove(key)
        check(T == ends[k] and y == outcome(t,h,T), f'Label error {key}')
        check(s == max(q for q in avail[k] if q <= t) and cf == int(s != t),
              f'Incorrect observation time {key}')
        check((n,z) == training[k,h], f'Fold count mismatch {key}')
        raw = float(row['probability'])
        check(math.isfinite(raw) and 0 <= raw <= 1, f'Invalid probability {key}')
        p = raw
        if m == 'historical_life':
            p = historical(ends,k,t,h)
        elif m == 'training_prevalence':
            p = Fraction(z,n)
        if isinstance(p,Fraction):
            check(math.isclose(float(p),raw,rel_tol=1e-14,abs_tol=0),
                  f'Benchmark differs from counts {key}')
        check(ref in (0,1), f'Invalid cross-check flag {key}')
        groups[h,m].append(dict(tool=k, horizon=h, review_cycle=t, source_cycle=s,
            carried_forward=cf, failure_cycle=T, actual=y, model=m,
            exported_probability=raw, p=p, ref=ref))
    check(not expected, f'Missing {len(expected)} scheduled rows')
    for rows in groups.values():
        rows.sort(key=lambda q:(q['tool'],q['review_cycle']))
    return groups


def metrics(rows):
    """Brier, ROC AUC with half credit for ties, and non-interpolated AP."""
    counts = defaultdict(Counter)
    for x in rows:
        counts[float(x['p'])][x['actual']] += 1
    brier = math.fsum((float(x['p'])-x['actual'])**2 for x in rows)/len(rows)
    pos = sum(x['actual'] for x in rows)
    neg = len(rows)-pos
    tp = fp = 0
    wins = ap = 0.0
    for p in sorted(counts, reverse=True):
        one,zero = counts[p][1], counts[p][0]
        wins += (tp+0.5*one)*zero
        tp,fp = tp+one,fp+zero
        ap += one*tp/(tp+fp)
    return dict(brier=brier, roc_auc=wins/(pos*neg), average_precision=ap/pos)


def simulate(rows, r):
    for x in rows:
        p, t, h, T, y = (x[k] for k in ('p','review_cycle','horizon','failure_cycle','actual'))
        d = reserve(p,r)
        event = ('covered_failure' if d else 'missed_failure') if y else (
            'unused_reservation' if d else 'correct_nonreservation')
        result = {k:v for k,v in x.items() if k not in ('p','ref')}
        result.update(probability_used=float(p), exact_fraction=str(p) if isinstance(p,Fraction) else '',
            ratio=r, threshold=1/(1+r), expected_reserve=1-float(p),
            expected_leave=r*float(p), reserve=d, block_from=t+1, block_through=t+h,
            last_observed_cycle=min(t+h,T), release_after_cycle=t+h if d and not y else '',
            outcome=event, penalty=loss(d,y,r))
        yield result


def summarise(rows):
    c = Counter(x['outcome'] for x in rows)
    tp,fp,fn,tn = [c[k] for k in ('covered_failure','unused_reservation',
                                  'missed_failure','correct_nonreservation')]
    return dict(decisions=len(rows), actual_failures=tp+fn, reservations=tp+fp,
                unused_reservations=fp, missed_failures=fn, covered_failures=tp,
                correct_nonreservations=tn, penalty=sum(x['penalty'] for x in rows),
                mean_penalty=sum(x['penalty'] for x in rows)/len(rows),
                coverage=tp/(tp+fn) if tp+fn else '',
                utilisation=tp/(tp+fp) if tp+fp else '')


def paired_decisions(log):
    by = defaultdict(dict)
    for x in log:
        if x['horizon'] == 5:
            by[x['tool'],x['review_cycle']][x['model']] = x
    for (k,t),g in sorted(by.items()):
        a,b = g['setup'],g['setup_both']
        row = dict(tool=k,review_cycle=t,failure_cycle=a['failure_cycle'],
                   actual=a['actual'],carried_forward=a['carried_forward'])
        for m in ('setup','setup_current','setup_vibration','setup_both'):
            row[m+'_probability'] = g[m]['probability_used']
            row[m+'_reserve'] = g[m]['reserve']
        row['both_minus_setup'] = b['penalty']-a['penalty']
        row['decision_changed'] = int(a['reserve'] != b['reserve'])
        yield row


def run(inputs, out):
    check(inputs.resolve() != out.resolve(), 'Use a distinct output directory')
    groups = load_and_check(read(inputs/'predictions.csv'), read(inputs/'Audit.csv'))
    log, summaries, changes = [], [], []
    for (h,m), rows in sorted(groups.items()):
        scoring = metrics(rows)
        for r in RATIOS:
            s = list(simulate(rows,r))
            summaries.append(dict(horizon=h,model=m,shortage_to_unused_ratio=r,
                                  threshold=1/(1+r),**summarise(s),**scoring))
            if r == 10:
                log.extend(s)
            for x,q in zip(rows,s):
                raw_d = reserve(x['exported_probability'],r)
                if raw_d != q['reserve']:
                    changes.append(dict(horizon=h,model=m,ratio=r,tool=x['tool'],
                        review_cycle=x['review_cycle'],actual=x['actual'],
                        exported_probability=x['exported_probability'],fraction=str(x['p']),
                        raw_decision=raw_d, audited_decision=q['reserve'],
                        penalty_change=q['penalty']-loss(raw_d,x['actual'],r)))
                if r == 10:
                    check(q['reserve'] == x['ref'], f'Flag mismatch {x}')
    # Only after replay, compare with independently supplied scores.
    key = lambda x: (int(x['horizon']), x['model'], int(x['shortage_to_unused_ratio']))
    refs = read(inputs/'Scores.csv')
    by = {key(z):z for z in refs}
    check(len(by) == len(refs) == len(summaries), 'Invalid reference grid')
    for row in summaries:
        ref = by[key(row)]
        for name, value in ref.items():
            if name == 'model':
                continue
            check(math.isclose(float(row[name]),float(value),abs_tol=1e-12,rel_tol=0),
                  f'{key(row)} {name} differs from reference')
    pairs = list(paired_decisions(log))
    per_tool = []
    for tool in sorted({x['tool'] for x in pairs}):
        g = [x for x in pairs if x['tool']==tool]
        per_tool.append(dict(tool=tool,decisions=len(g),
            different_actions=sum(x['decision_changed'] for x in g),
            both_minus_setup=sum(x['both_minus_setup'] for x in g),
            both_vs_current_changes=sum(x['setup_both_reserve']!=x['setup_current_reserve'] for x in g)))
    save(out/'replay_r10.csv',log)
    save(out/'checked_scores.csv',summaries)
    save(out/'comparisons_H5_r10.csv',pairs)
    save(out/'per_tool_H5_r10.csv',per_tool)
    save(out/'rounding_differences.csv',changes,fields=['horizon','model','ratio','tool','review_cycle',
        'actual','exported_probability','fraction','raw_decision','audited_decision','penalty_change'])
    print('Validated',len(log),'rows and',len(summaries),'score configurations.')
    print('Rounding differences by ratio',dict(Counter(x['ratio'] for x in changes)))
    for z in summaries:
        if z['shortage_to_unused_ratio']==10:
            print(z['horizon'], z['model'], z['decisions'], z['unused_reservations'],
                  z['missed_failures'], z['penalty'])
    print('Results folder',out)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,default=ROOT/'input')
    parser.add_argument('--out',type=Path,default=ROOT/'results')
    args=parser.parse_args()
    run(args.input,args.out)
