"""Focused regression tests for the supplied M7 export, using only unittest."""
from fractions import Fraction
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
import math
import replay as rp


class DecisionTests(TestCase):
    def test_ties_and_neighbours(self):
        for r in rp.RATIOS:
            p=1/(1+r)
            self.assertEqual(rp.reserve(math.nextafter(p, 0.), r), 0)
            self.assertEqual(rp.reserve(p,r),1)
            self.assertEqual(rp.reserve(Fraction(1,r+1),r),1)
            self.assertEqual(rp.reserve(math.nextafter(p, 1.), r),1)

    def test_bad_probability(self):
        for p in [-.1,1.1,float('nan'),float('inf')]:
            with self.assertRaises(ValueError):
                rp.reserve(p,10)

    def test_cutoff(self):
        self.assertEqual([rp.reserve(0,10),rp.reserve(1,10)],[0,1])
        self.assertEqual([rp.reserve(.056524046949932,r) for r in [10,20]],[0,1])

    def test_event_window(self):
        self.assertEqual([rp.outcome(6,5,T) for T in [7,11,12]],[1,1,0])
        for t in [11,12]:
            with self.assertRaises(ValueError):
                rp.outcome(t,5,11)

    def test_outcomes(self):
        self.assertEqual([rp.loss(d,y,10) for d in [0,1] for y in [0,1]],[0,10,1,0])

    def test_history_excludes_held(self):
        ends={i:40 for i in range(12)}
        ends[1]=31
        ends[0]=28
        self.assertEqual(rp.historical(ends,0,26,5),Fraction(1,11))
        self.assertEqual(rp.historical(ends,0,40,5),1)

    def test_expiry(self):
        rows=[dict(p=0.2,review_cycle=t,horizon=5,failure_cycle=16,actual=int(t==11),
                   ref=0) for t in [1,6,11]]
        out=list(rp.simulate(rows,10))
        self.assertEqual([x['release_after_cycle'] for x in out],[6,11,''])
        self.assertEqual([x['penalty'] for x in out],[1,1,0])


class FileTests(TestCase):
    def setUp(self):
        self.rows=rp.read(rp.ROOT/'input'/'predictions.csv')
        self.audit=rp.read(rp.ROOT/'input'/'Audit.csv')

    def test_detect_missing(self):
        with self.assertRaises(ValueError):
            rp.load_and_check(self.rows[1:],self.audit)

    def test_detect_duplicate(self):
        with self.assertRaises(ValueError):
            rp.load_and_check(self.rows+[self.rows[0]],self.audit)

    def test_detect_future_source(self):
        self.rows[0]['source_cycle']='3'
        with self.assertRaises(ValueError):
            rp.load_and_check(self.rows,self.audit)

    def test_replay(self):
        with TemporaryDirectory() as t, redirect_stdout(StringIO()):
            d=Path(t)
            rp.run(rp.ROOT/'input',d)
            log=rp.read(d/'replay_r10.csv')
            self.assertEqual(len(log),5537)
            pairs=rp.read(d/'comparisons_H5_r10.csv')
            self.assertEqual(len(pairs),198)
            self.assertEqual(sum(int(x['both_minus_setup']) for x in pairs),-16)
            self.assertEqual(sum(int(x['decision_changed']) for x in pairs),15)
            self.assertTrue(all(x['setup_current_reserve']==x['setup_both_reserve'] for x in pairs))
            self.assertEqual(len(rp.read(d/'checked_scores.csv')),126)
            z=rp.read(d/'rounding_differences.csv')
            self.assertEqual(rp.Counter(x['ratio'] for x in z),{'10':33,'2':9})
            self.assertEqual(set(x['model'] for x in z),{'historical_life'})

if __name__ == '__main__':
    main()
