import json,sys,pathlib,math,unittest
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'app'))
import engine,outlook,online_assistant
from i18n import set_language
from charts import trend_figure
from presentation import theme_css,table
from estimation import validation_folds,BOUNDED

class OutlookTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.source=engine.load_data()
  cls.history=engine.load_data(ROOT/'data/panel_2005_2025/analysis_with_estimates.json')
  cls.pred=engine.load_data(ROOT/'data/forecast_2026_2027/outlook.json')
  cls.data=outlook.extend(cls.history,cls.pred)
  cls.ix=engine.index(cls.data)
 def tearDown(self):set_language('fa')
 def test_no_history_changed(self):
  self.assertEqual(self.data['years'],list(range(2005,2028)))
  self.assertEqual(self.history['panel'],[r for r in self.data['panel'] if r['year']<=2025])
  self.assertEqual(outlook.coverage(self.source),dict(IRN=(989,1071),EGY=(1010,1071)))
 def test_publications_and_forecasts(self):
  codes={m['code'] for m in self.source['catalog'] if m['kind']=='source'}
  for co,count,patents,rank in [('IRN',27,11091,81),('EGY',31,519,83)]:
   published=[r for r in self.source['panel'] if r['year']==2025 and r['country']==co and r['indicator'] in codes and r['value'] is not None]
   self.assertEqual(len(published),count)
   self.assertEqual(self.ix[co,'IP.PAT.RESD',2025]['value'],patents)
   self.assertTrue(self.ix[co,'IP.JRN.ARTC.SC',2025]['is_estimated'])
   r=self.ix[co,'GII.RANK',2026]
   self.assertEqual(r['value'],rank)
   self.assertFalse(r['is_forecast'] or r['is_estimated'])
   self.assertIsNone(self.ix.get((co,'GII.RANK',2027),{}).get('value'))
   for k in codes-{'GII.RANK'}:
    row=self.ix[co,k,2025]
    if row['is_estimated']:self.assertEqual(row['estimation_method'],self.ix[co,k,2026]['estimation_method'])
 def test_coverage_distinguishes_mixed_series(self):
  for lang,q,bad in [('fa','پوشش این شاخص در ایران و مصر چقدر است؟','تمام مقادیر پیش‌بینی می‌شوند.'),('en','Coverage of this indicator','All data are forecasts.')]:
   set_language(lang)
   g=online_assistant.prepare(self.data,q,'GB.XPD.RSDV.GD.ZS',2005,2027)
   self.assertEqual(g['coverage_counts'],dict(IRN=(11,10,2,0),EGY=(20,1,2,0)))
   self.assertNotIn(bad,online_assistant.short_answer(g,bad))
   for item in g['qualitative_facts']:
    if item['id'].startswith('availability|'):
     for term in (['منتشرشده','تخمین','پیش‌بینی'] if lang=='fa' else ['published','estimates','forecasts']):self.assertIn(term,item['text'])
 def test_rebuild_ignores_estimates_and_future(self):
  # Same runtime must reproduce the result exactly, even with masked and future rows present.
  self.assertEqual(outlook.build(self.data),outlook.build(self.source))
 def test_saved_outlook_matches_source_rebuild(self):
  # BLAS/LAPACK may differ in the last few bits across Windows and Linux.
  # Only continuous numeric outputs may vary. Every selection and flag must match.
  actual=outlook.build(self.source)
  self.assertEqual(actual.keys(),self.pred.keys())
  for key,expected in self.pred.items():
   if key not in ('panel','decisions','scores'):
    self.assertEqual(actual[key],expected)
    continue
   self.assertEqual(len(actual[key]),len(expected))
   for row,ref in zip(actual[key],expected):
    self.assertEqual(row.keys(),ref.keys())
    for field,v in ref.items():
     if field in ('value','validation_MAE','MAE','normalized_MAE','RMSE') and isinstance(v,float):
      self.assertTrue(math.isclose(row[field],v,rel_tol=1e-12,abs_tol=1e-12),
                      (key,ref['country'],ref['indicator'],field,row[field],v))
     else:self.assertEqual(row[field],v)
 def test_coverage_grid(self):
  self.assertEqual(len(self.ix),len(self.data['panel']))
  self.assertEqual(len(self.pred['panel']),216)
  self.assertEqual(len(self.pred['decisions']),100)
  for r in self.pred['panel']:
   self.assertTrue(math.isfinite(r['value']) and r['is_forecast'] and not r['is_estimated'])
   self.assertIsNone(r['original_value'])
   if r['indicator'] in BOUNDED:self.assertTrue(0<=r['value']<=100)
  self.assertFalse(any(r['indicator']=='GII.RANK' for r in self.pred['panel']))
 def test_selection_and_timing(self):
  for d in self.pred['decisions']:
   scores=[s for s in self.pred['scores'] if s['indicator']==d['indicator'] and s['country']==d['country']]
   self.assertEqual(len(scores),4)
   self.assertEqual(d['validation_MAE'],min(s['MAE'] for s in scores if s['stable']))
   observed={r['year']:r['value'] for r in engine.series(self.source,d['indicator'],d['country']) if r['value'] is not None}
   self.assertEqual(d['horizon'],2027-max(observed))
   for train,targets in validation_folds(observed,'trailing',d['horizon'])[0]:
    self.assertLess(max(train),min(targets))
    self.assertLessEqual(max(targets),2025)
 def test_derived(self):
  for c in outlook.COUNTRIES:
   for y in outlook.YEARS:
    v=lambda k:self.ix[c,k,y]['value']
    self.assertAlmostEqual(v('PATENTS_PM'),1e6*v('IP.PAT.RESD')/v('SP.POP.TOTL'))
    self.assertAlmostEqual(v('ARTICLES_PM'),1e6*v('IP.JRN.ARTC.SC')/v('SP.POP.TOTL'))
    self.assertAlmostEqual(v('PATENT_NR_R'),v('IP.PAT.NRES')/v('IP.PAT.RESD'))
    self.assertAlmostEqual(v('LF_GENDER_GAP'),v('SL.TLF.CACT.ZS')-v('SL.TLF.CACT.FE.ZS'))
 def test_chart_and_table(self):
  for dark in (True,False):
   t=theme_css(dark)[1]
   fig=trend_figure(self.data,'IP.PAT.RESD',2005,2027,t,'applications',True)
   paths=[x for x in fig.data if x.mode=='markers' and x.marker.color==t['green']]
   self.assertEqual(len(paths),2)
   for path in paths:self.assertEqual(tuple(path.x),outlook.YEARS)
   for x in fig.data:
    if x.mode=='lines+markers':self.assertFalse(any(y>2025 and val is not None for y,val in zip(x.x,x.y)))
    if x.line.color==t['red']:self.assertFalse(any(y and y>2025 for y in x.x))
   self.assertEqual(len(trend_figure(self.data,'IP.PAT.RESD',2026,2027,t,'',False,False).data),4)
  html=table(['year'],[[2025],[2027]],{(0,0)},{(1,0)})
  self.assertIn('class="forecast"><bdi>2027',html)
  self.assertIn('class="estimated"><bdi>2025',html)
 def test_single_year_cannot_support_a_trend(self):
  from assistant import check_snapshot
  for text in ['مقدار شاخص ممکن است افزایشی یا ثابت باشد.','The forecast implies growth over time.']:
   with self.assertRaises(ValueError):check_snapshot(text)
  self.assertIn('پیش‌بینی',check_snapshot('این پیش‌بینی برای هر دو کشور با عدم‌قطعیت همراه است.'))
 def test_assistant(self):
  for lang,q,mark in [('fa','پیش‌بینی این شاخص در ۲۰۲۷ چقدر است؟','پیش‌بینی'),('en','What is the forecast for this indicator in 2027?','forecast')]:
   set_language(lang)
   ask=lambda question,code='IP.PAT.RESD':online_assistant.prepare(self.data,question,code,2005,2027)
   g=ask(q)
   self.assertTrue(g['needs_model'] and g['has_forecast'])
   self.assertIn(mark,g['compact_numeric'])
   self.assertIn('9,732.121',g['compact_numeric'])
   self.assertFalse(ask('2031')['needs_model'])
   self.assertFalse(ask(q,'GII.RANK')['needs_model'])
   self.assertFalse(ask('2025')['has_forecast'])
   self.assertIn('2',ask('پوشش این شاخص' if lang=='fa' else 'coverage of this indicator')['compact_numeric'])