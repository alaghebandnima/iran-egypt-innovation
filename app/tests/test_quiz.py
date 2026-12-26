import csv
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'app'))
import quiz


class QuizTests(unittest.TestCase):
    def test_questions(self):
        self.assertEqual(len(quiz.BANK), 20)
        for lang in (0, 1):
            self.assertEqual(len({q[lang][0] for q in quiz.BANK}), 20)
            for pair in quiz.BANK:
                self.assertEqual(len(pair[lang]), 5)
                self.assertEqual(len(set(pair[lang][1:])), 4)

    def test_country_facts_from_source(self):
        with (ROOT / 'data/panel_2005_2025/panel_long.csv').open(encoding='utf-8-sig') as file:
            source = {(r['country'],r['indicator'],int(r['year'])):float(r['value'])
                      for r in csv.DictReader(file) if r['status']=='source_reported' and r['value']}
        pop = 'SP.POP.TOTL'
        ir,eg = 'IRN','EGY'
        def patents(c):
            return source[c,'IP.PAT.RESD',2022]/source[c,pop,2022]
        self.assertGreater(patents(ir),patents(eg))
        self.assertLess(source[ir,'TX.VAL.TECH.CD',2022],source[eg,'TX.VAL.TECH.CD',2022])
        self.assertLess(source[ir,pop,2025],source[eg,pop,2025])

    def test_revised_answers_and_year_after_shuffle(self):
        keys = {
            4: ('سرریز دانش', 'Knowledge spillover'),
            9: ('نوآوری باز خروجی', 'Outbound open innovation'),
            11: ('تجاری‌سازی', 'Commercialization'),
            12: ('ایران', 'Iran'),
            16: ('افت جایگاه نسبی', 'Lower relative standing'),
            19: ('افزایش', 'It rises'),
            20: ('دو سال آخر', 'Last two years'),
        }
        g = quiz.start('Test', now=0)
        g['order'] = list(reversed(range(20)))
        for i,k in enumerate(g['order']):
            correct = g['options'][i].index(0)
            for j,lang in enumerate(('fa','en')):
                s = quiz.snapshot(g,lang,i+1)
                self.assertEqual(s['year'], ('۲۰۲۲','2022')[j] if k==10 else None)
                if k+1 in keys:
                    self.assertEqual(s['options'][correct],keys[k+1][j])
            quiz.advance(g,dict(kind='pick',id=g['id'],turn=i,choice=correct),i+1)
        for lang,year in [('fa','۲۰۲۲'),('en','2022')]:
            result = quiz.snapshot(g,lang)
            self.assertEqual(result['score'],20)
            self.assertTrue(result['review'][9][0].startswith(year))

    def test_identity(self):
        for bad in [None,'','---','@','<b>hi</b>','a'*21,'a\u202eb']:
            with self.assertRaises(ValueError):
                quiz.start(bad)
        self.assertEqual(quiz.player_name(' @Player_۱ '),'Player_۱')
        self.assertEqual(quiz.identity('كيان'),quiz.identity('کیان'))

    def test_shuffle(self):
        a = quiz.start('A')
        b = quiz.start('B',a['order'])
        self.assertTrue(all(i!=j for i,j in zip(a['order'],b['order'])))
        self.assertEqual(sorted(b['order']),list(range(20)))
        for arr in b['options']:
            self.assertEqual(sorted(arr),list(range(4)))

    def test_invalid_moves_and_timeout(self):
        g = quiz.start('A',now=5)
        msg = dict(id=g['id'],turn=0,kind='pick',choice=1)
        for update in [{'choice':True},{'choice':4},{'choice':-1},{'turn':-1},{'id':'old'},{'kind':'end'}]:
            self.assertIsNone(quiz.advance(g,{**msg,**update},6))
        self.assertFalse(g['picks'])
        quiz.advance(g,msg,6)
        self.assertIsNone(quiz.advance(g,msg,7))
        self.assertIsNone(quiz.advance(g,dict(msg,turn=1),6.2))
        self.assertEqual(quiz.snapshot(g,'fa',6.1)['remaining'],59)
        self.assertIsNone(quiz.advance(g,dict(msg,turn=1,kind='end'),65.2))
        self.assertTrue(quiz.advance(g,dict(msg,turn=1),65.5)['timeout'])
        self.assertEqual(len(g['picks']),1)
        self.assertEqual(sum(r[1] is None for r in quiz.snapshot(g,'en')['review']),19)

    def test_scoring_and_localization(self):
        g = quiz.start('N',now=0)
        for i in range(20):
            k = g['options'][i].index(0)
            for lang,j in [('fa',0),('en',1)]:
                state = quiz.snapshot(g,lang,i+1)
                self.assertNotIn('review',state)
                self.assertNotIn('correct',state)
                self.assertEqual(state['options'][k],quiz.BANK[g['order'][i]][j][1])
            pick = (k+1)%4 if i in (4,13) else k
            feedback = quiz.advance(g,dict(kind='pick',turn=i,id=g['id'],choice=pick),i+1)
            self.assertEqual(feedback['correct'],k)
            if k!=pick:
                self.assertEqual(g['streak'],0)
        state = quiz.snapshot(g,'fa')
        self.assertEqual((state['score'],state['combo'],state['errors'],state['ms']),(18,8,2,12400))
        self.assertEqual(sum(a==b for _,a,b in state['review']),18)
        self.assertTrue(g['done'])

    def test_leaderboard(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'db'
            def record(name, score=12, errors=1, ms=15000):
                return quiz.standings(dict(name=name,score=score,errors=errors,ms=ms,combo=3),path)
            self.assertEqual(quiz.standings(path=path),([],None))
            record('Alpha')
            record('B',errors=0)
            record('C',ms=14000)
            rows, rank = record('alpha',score=9)
            self.assertEqual([r['name'] for r in rows],['B','C','Alpha'])
            self.assertEqual(rank,3)
            with ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(lambda i:record(str(i),score=7),range(25)))
            rows,rank = record('ALPHA',score=20,errors=0)
            self.assertEqual(len(rows),20)
            self.assertEqual(rank,1)
            self.assertEqual(rows[0]['score'],20)
            self.assertGreater(record('last',score=0)[1],20)


if __name__ == '__main__':
    unittest.main()
