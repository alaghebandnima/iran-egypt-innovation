from __future__ import annotations
import sys,pathlib,json,html
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import streamlit as st
import pandas as pd
import time
import online_assistant
from i18n import L,set_language,language,country,metric_name,metric_note,method_name,source_status,KIND_EN,EVENTS_EN
from engine import series,period_summary,annual_comparison,number,grounded_answer,explain_with_ollama
from estimation import select_method,KINDS
from presentation import fa,unit,GROUPS,theme_css,decorate,countries,table,kpi,footer
from charts import trend_figure
from about import about_page
from quiz_ui import render_quiz
from roadmap import coverage_cards, roadmap
from rail import sections
from outlook import extend, CUTOFF
from selection import valid_group,indicator_options,valid_indicator
ROOT=pathlib.Path(__file__).resolve().parents[1];P=ROOT/'data/panel_2005_2025'
set_language('en' if st.session_state.get('language_en',False) else 'fa')
st.set_page_config(page_title=L('ایران و مصر | فناوری و نوآوری','Iran and Egypt | Technology and Innovation'),page_icon='📊',layout='wide',initial_sidebar_state='auto')
with st.container(key='topbar'):
 st.markdown(decorate(),unsafe_allow_html=True)
 with st.container(key='theme_control'):
  dark=st.toggle(L('حالت تیره','Dark mode'),value=True,key='dark_mode')
  english=st.toggle('English',value=False,key='language_en')
 set_language('en' if english else 'fa')
css,tokens=theme_css(dark);st.markdown(css,unsafe_allow_html=True)
@st.cache_data
def read_file(path,version):return json.loads(pathlib.Path(path).read_text('utf-8'))
def read(name):
 p=P/name;return read_file(str(p),p.stat().st_mtime_ns)
source=read('dashboard_data.json');analysis=read('analysis_with_estimates.json');details=read('estimation_details.json');meta={m['code']:m for m in source['catalog']}
F=ROOT/'data/forecast_2026_2027'
fp=F/'outlook.json'
outlook=read_file(str(fp),fp.stat().st_mtime_ns)
def markup(text):st.markdown(text,unsafe_allow_html=True)
def answer_markup(text,result):
 import re
 safe=html.escape(text)
 safe=re.sub(r'(-?[0-9][0-9,.]*)(?= [(](?:تخمین پروژه|project estimate)[)])',r'<span class="estimated">\1</span>',safe)
 if not result.get('has_forecast'):return safe
 return re.sub(r'(-?[0-9][0-9,.]*)(?= [(](?:پیش‌بینی|forecast)[)])',r'<span class="forecast">\1</span>',safe)
def name(m):return fa(metric_name(m)) if language()=='fa' else metric_name(m)
def show(headers,rows,red=None,green=None):markup(table(headers,rows,red,green))
def download_report(key):
 p=ROOT/'outputs/local_outlook/estimation_methodology_fa.pdf'
 if not p.exists():p=ROOT/'app/assets/estimation_methodology_fa.pdf'
 if p.exists():st.download_button(L('گزارش متودولوژی تخمین','Estimation methodology report'),p.read_bytes(),'گزارش متودولوژی تخمین.pdf','application/pdf',key=key,on_click='ignore')
def capture_group(key):
 st.session_state['selected_group_code']=valid_group(source['catalog'],st.session_state.get(key))
def capture_indicator(key):
 value=st.session_state.get(key)
 if value in meta:st.session_state['selected_metric_code']=value
with st.sidebar:
 st.markdown('### '+L('ایران × مصر','Iran × Egypt'));st.caption(L('مدیریت فناوری و نوآوری','Technology and innovation management'))
 markup('<div class="period-note">'+L('داده‌های تاریخی ۲۰۰۵ تا ۲۰۲۵','History 2005–2025')+'<br><span>'+L('پیش‌بینی ۲۰۲۶ و ۲۰۲۷','Forecast 2026–2027')+'</span></div>')
 group_key='metric_group_'+language();indicator_key='selected_indicator_'+language()
 st.session_state[group_key]=valid_group(source['catalog'],st.session_state.get('selected_group_code','ALL'))
 group=st.selectbox(L('گروه شاخص','Indicator group'),['ALL']+list(dict.fromkeys(m['group'] for m in source['catalog'])),format_func=lambda g:L('همهٔ گروه‌ها','All groups') if g=='ALL' else g if english else GROUPS.get(g,g),key=group_key,on_change=capture_group,args=(group_key,))
 group=valid_group(source['catalog'],group)
 options=indicator_options(source['catalog'],group)
 st.session_state[indicator_key]=valid_indicator(options,st.session_state.get('selected_metric_code'))
 code=st.selectbox(L('شاخص مورد بررسی','Selected indicator'),options,format_func=lambda c:name(meta[c]) if c in meta else '',key=indicator_key,on_change=capture_indicator,args=(indicator_key,))
 code=valid_indicator(options,code)
 st.session_state['selected_metric_code']=code
 start,end=st.slider(L('بازهٔ نمایش','Display period'),2005,2027,(2005,2027),key='display_period')
 estimates=st.toggle(L('تکمیل شکاف‌های تاریخی','Fill historical gaps'),True,key='include_estimates')
 events=st.toggle(L('نمایش رویدادهای خارجی و تاریخی','Show external and historical events'),True,key='show_events')
 world=st.toggle(L('مرجع جهانی در دورهٔ تاریخی','Historical world reference, if available'),False,key='show_world')
 st.divider();st.caption(L('ایران: آبی · مصر: طلایی · تخمین: قرمز · پیش‌بینی: سبز','Iran: blue · Egypt: gold · Estimates: red · Forecasts: green'))
 with st.expander(L('دریافت داده‌ها و گزارش','Download data and reports')):
  xlsx=ROOT/'outputs/local_outlook/Iran_Egypt_2005_2027.xlsx'
  if xlsx.exists():st.download_button(L('اکسل کامل ۲۰۰۵ تا ۲۰۲۷','Full workbook 2005–2027'),xlsx.read_bytes(),xlsx.name,key='all_years')
  for key,label in [('panel',L('پیش‌بینی‌های ۲۰۲۶ و ۲۰۲۷','Forecasts 2026–2027')),('scores',L('ارزیابی روش‌های پیش‌بینی','Forecast validation scores'))]:
   f=F/('forecast_'+key+'.csv')
   st.download_button(label,f.read_bytes(),f.name,'text/csv',key='future_'+key)
  st.caption(L('داده‌های تاریخی ۲۰۰۵ تا ۲۰۲۵','Historical series 2005–2025'))
  for filename,label in [('estimation_estimates.csv',L('فهرست تخمین‌ها','Project estimates')),('estimation_scores.csv',L('خطای روش‌ها در اعتبارسنجی','Validation errors by method'))]:st.download_button(label,(P/filename).read_bytes(),filename,'text/csv',key=filename)
  for filename,label in [('Iran_Egypt_2005_2025.xlsx',L('اکسل داده‌های اصلی','Source-data Excel workbook')),('Iran_Egypt_With_Estimates.xlsx',L('اکسل همراه تخمین‌ها','Excel workbook with project estimates'))]:
   p=ROOT/'outputs/iran_egypt_2005_2025'/filename
   if p.exists():st.download_button(label,p.read_bytes(),filename,key=filename)
  download_report('sidebar_report')
data=extend(analysis if estimates else source,outlook);m=meta[code];u=unit(m)
summary=period_summary(data,code,start,end);base=period_summary(dict(source,panel=source['panel']+source['published_after_cutoff']),code,start,end)
ir=series(data,code,'IRN',start,end);eg=series(data,code,'EGY',start,end)
tabs=sections()
with tabs[0]:
 markup('<div class="eyebrow">'+L('رصد فناوری و نوآوری · ۲۰۰۵ تا ۲۰۲۵','TECHNOLOGY & INNOVATION · 2005–2025')+' &nbsp; <span>'+L('پیش‌بینی ۲۰۲۶ و ۲۰۲۷','FORECAST 2026–2027')+'</span></div>')
 st.title(L('فناوری و نوآوری در ایران و مصر','Technology and innovation in Iran and Egypt'))
 markup('<div class="hero-lead">'+L(f'۲۱ سال دادهٔ تاریخی و دو سال پیش‌بینی · {source["summary"]["source_metrics"]} شاخص منبع و {source["summary"]["derived_metrics"]} شاخص محاسبه‌شده',f'21 years of history and two years of forecasts · {source["summary"]["source_metrics"]} source and {source["summary"]["derived_metrics"]} derived indicators')+'</div>')
 markup(countries())
 markup('<div class="status-key"><span class="estimated">'+L('قرمز · تخمین سال‌های فاقد دادهٔ منبع','Red · Historical gaps filled by the project')+'</span><span class="forecast">'+L('سبز · پیش‌بینی بر پایهٔ داده‌های تا ۲۰۲۵','Green · Forecast using data through 2025')+'</span></div>')
 st.subheader(name(m));st.caption(L('واحد: ','Unit: ')+u)
 common=summary['common_years']
 first,last=(common[0],common[-1]) if common else (None,None)
 future=any(r.get('is_forecast') and r['year'] in common for r in ir+eg)
 hist=any(r.get('is_estimated') and r['year'] in common for r in ir+eg)
 cards=[kpi(L('سال‌های قابل مقایسه','Comparable years'),f'{len(common)} / {end-start+1}',L(f'با دادهٔ منبع: {len(base["common_years"])} سال',f'With source values: {len(base["common_years"])} years')),
        kpi(L('دورهٔ مقایسه','Comparison period'),str(first) if common and first==last else f'{first}–{last}' if common else '—')]
 for co,rs in [('IRN',ir),('EGY',eg)]:
  flag=any(r.get('is_estimated') and r['year'] in (first,last) for r in rs)
  cards.append(kpi(L('تغییر ','Change · ')+country(co),number(summary['country'][co]['change']) if len(common)>1 else '—',u,flag,future))
 markup('<div class="metrics-grid">'+''.join(cards)+'</div>')
 if code=='GII.RANK':st.info(L('رتبهٔ ۲۰۲۶ از وایپو است و در پوشش تاریخی محاسبه نمی‌شود. با تغییر تعداد کشورها و روش رتبه‌بندی، بازسازی یا پیش‌بینی رتبه قابل اتکا نیست.','The 2026 WIPO rank is published and excluded from historical coverage. Changes in country coverage and ranking methods preclude reliable reconstruction or forecasting.'))
 if common or any(r['value'] is not None for r in ir+eg):
  st.plotly_chart(trend_figure(data,code,start,end,tokens,u,world,events),width='stretch',theme=None,config={'displaylogo':False,'responsive':True})
 if future:
  markup('<div class="period-note">'+L('تغییر و میانگین این بازه شامل پیش‌بینی است. برای مقایسهٔ تاریخی، پایان بازه را روی ۲۰۲۵ بگذارید.','Changes and means for this period include forecasts. Set the end year to 2025 for a historical comparison.')+'</div>')
 rows=[];red=set();green=set()
 for i,(co,rs) in enumerate([('IRN',ir),('EGY',eg)]):
  stats=summary['country'][co]
  n=sum(bool(r.get('is_estimated')) for r in rs)
  nf=sum(bool(r.get('is_forecast')) for r in rs)
  rows.append([country(co),sum(r['value'] is not None for r in rs)-n-nf,n,nf,number(stats['first']),number(stats['last']),number(stats['mean_common'])])


  for j,years in [(4,[first]),(5,[last]),(6,common)]:
   if any(r['year'] in years and r.get('is_forecast') for r in rs):green.add((i,j))
   elif any(r['year'] in years and r.get('is_estimated') for r in rs):red.add((i,j))
 show(L(['کشور','سال با دادهٔ منبع','سال تخمینی','سال پیش‌بینی','ابتدای دورهٔ مشترک','انتهای دورهٔ مشترک','میانگین مشترک'],['Country','Source years','Estimated years','Forecast years','First common value','Last common value','Common-year mean']),rows,red,green)
 st.markdown('#### '+L('مقایسهٔ سال‌به‌سال','Year-by-year comparison'))
 annual=annual_comparison(data,code,start,end);rows=[];red=set();green=set();export=[]
 for i,(a,b,r) in enumerate(zip(ir,eg,annual)):
  af=a.get('is_estimated',False);bf=b.get('is_estimated',False)
  f=a.get('is_forecast',False) or b.get('is_forecast',False)
  status=L('پیش‌بینی پروژه','Project forecast') if f else L('بدون پیش‌بینی','Not forecast') if r['year']>CUTOFF and r['IRN'] is None else L('دارای تخمین پروژه','Includes project estimate') if af or bf else L('برآورد منتشرشدهٔ سوئید','Published SWIID estimates') if m.get('source_is_estimated') and r['IRN'] is not None and r['EGY'] is not None else L('منتشرشده در منبع','Published source values') if r['IRN'] is not None and r['EGY'] is not None else L('پوشش ناقص','Incomplete coverage')
  rows.append([r['year'],number(r['IRN']),number(r['EGY']),number(r['difference']),number(r['ratio']),status])
  if af:red.add((i,1))
  if bf:red.add((i,2))
  if af or bf:red.update([(i,3),(i,4)])
  if f:green.update((i,j) for j in (1,2,3,4))
  export.append(dict(**r,IRN_estimated=af,EGY_estimated=bf,IRN_forecast=a.get('is_forecast',False),EGY_forecast=b.get('is_forecast',False),IRN_source_estimated=a.get('source_is_estimated',False),EGY_source_estimated=b.get('source_is_estimated',False),indicator=code,unit=u))
 show(L(['سال','ایران','مصر','اختلاف ایران − مصر','نسبت ایران به مصر','وضعیت'],['Year','Iran','Egypt','Iran − Egypt','Iran / Egypt','Status']),rows,red,green)
 st.download_button(L('دریافت جدول با برچسب تخمین و پیش‌بینی','Download table with estimate and forecast flags'),pd.DataFrame(export).to_csv(index=False).encode('utf-8-sig'),'annual_comparison.csv','text/csv')
 with st.expander(L('روش پیش‌بینی همین شاخص','Forecast method for this indicator')):
  forecast_rows=[d for d in outlook['decisions'] if d['indicator']==code]
  if forecast_rows:
   show(L(['کشور','بازهٔ پیش‌بینی','آخرین سال منبع','روش','افق واقعی / آزمون','میانگین خطای مطلق','پنجره‌ها'],['Country','Forecast','Last source year','Method','Horizon / tested','Mean absolute error','Windows']),[[country(d['country']),'2026–2027',d['last_source_year'],method_name(d['method']),f'{d["horizon"]} / {d["validated_length"]}',number(d['validation_MAE']),d['folds']] for d in forecast_rows])
   if any(d['match']!='matched' for d in forecast_rows):st.warning(L('برای ایران فقط آزمون کوتاه‌تر ممکن بود. نتیجهٔ بلندمدت عدم‌قطعیت بیشتری دارد.','Only a shorter test was feasible for Iran. Long-range uncertainty is higher.'))
   for d in forecast_rows:
    if d['stability_fallback']:st.caption(country(d['country'])+L(' · مسیر کم‌خطاتر از حد پایداری گذشت و روش پایدار بعدی انتخاب شد.',' · The lowest-error path exceeded the stability limit. The next best eligible model was used.'))
  elif m['kind']=='derived':st.write(L('برای هر سال، فرمول شاخص روی پیش‌بینی همان سالِ ورودی‌ها اعمال شد.','The formula is applied to same-year forecasts of the inputs.'));st.code(m['formula'])
  else:st.write(L('رتبه برون‌یابی نمی‌شود.','Ranks are not extrapolated.'))
 with st.expander(L('روش تخمین همین شاخص','Estimation method for this indicator')):
  ds=[d for d in details['decisions'] if d['indicator']==code]
  show(L(['کشور','سال‌های تخمینی','روش منتخب','افق انتخاب روش / آزمون','میانگین قدرمطلق خطا'],['Country','Project-estimated years','Selected method','Selection / validation horizon','Mean absolute error']),[[country(d['country']),d['target_years'],method_name(d['method']),f'{d["selection_horizon"]} / {d["validated_length"]}',number(d['validation_MAE'])] for d in ds])
  st.caption(L('در انتهای سری، افق انتخاب روش تا ۲۰۲۷ امتداد دارد. اگر آزمون هم‌طول ممکن نباشد، شکاف کوتاه‌تر یا مشاهدهٔ منفرد آزموده می‌شود؛ تعمیم به شکاف بلندتر اطمینان کمتری دارد.','For trailing gaps, selection covers the full path through 2027. When a matched-length test is unavailable, shorter gaps or single observations are tested. Applying the result to a longer gap is less certain.'))
 with st.expander(L('رویدادهای خارجی و تاریخی','External and historical events')):
  for e in source['events']:
   if start<=e['year']<=end:
    title=EVENTS_EN[(e['country'],e['year'])] if english else fa(e['title_fa'])
    st.markdown(f'**{e["year"]} · {country(e["country"])}** — {title}')
    if e.get('source_url'):st.link_button(L('منبع رویداد','Event source'),e['source_url'],key='event_'+str(e['year'])+e['country'])
  st.caption(L('هم‌زمانی رویداد و تغییر شاخص به‌تنهایی رابطهٔ علّی را ثابت نمی‌کند.','An event occurring alongside an indicator change does not establish causation.'))
 with st.expander(L('تعریف و منبع شاخص','Indicator definition and source')):
  if code in ('IP.PAT.RESD','IP.PAT.NRES','PATENTS_PM','PATENT_NR_R','GII.RANK'):
   for c in ('IRN','EGY'):
    ref=next(r for r in source['panel'] if r['country']==c and r['year']==2025 and r['indicator']==('IP.PAT.RESD' if code!='GII.RANK' else code))
    st.link_button(country(c)+L(' · منبع وایپو',' · WIPO profile'),ref['source_url'],key='profile_'+c)
  st.write(metric_note(m));st.code(code);st.link_button(L('صفحهٔ منبع','Source page'),m['source_url'])
  if m.get('formula'):st.code(m['formula'])
with tabs[1]:
 st.subheader(L('پیشنهاد برای کشورها','Country recommendations'))
 st.caption(L('داده‌های تاریخی ۲۰۰۵ تا ۲۰۲۵ و پیش‌بینی‌های ۲۰۲۶ و ۲۰۲۷ در این بخش مستقل از فیلترهای صفحهٔ مقایسه‌اند.','This section uses historical data for 2005–2025 and forecasts for 2026–2027, independently of the comparison filters.'))
 pdf=ROOT/'outputs/local_outlook/analytical_comparison_fa.pdf'
 if not pdf.exists():pdf=ROOT/'app/assets/analytical_comparison_fa.pdf'
 st.download_button(L('دانلود مقایسهٔ تحلیلی دو کشور (پی‌دی‌اف)','Download analytical comparison (Persian PDF)'),pdf.read_bytes(),'مقایسه تحلیلی دو کشور.pdf','application/pdf',key='analytical_pdf_download',on_click='ignore',icon=':material/download:')
 markup('<div class="status-key"><span>'+L('آبی و طلایی · دادهٔ منبع یا محاسبه از آن','Blue and gold · Published data or calculations from them')+'</span><span class="estimated">'+L('قرمز · تخمین سال‌های فاقد داده','Red · Estimates for missing values only')+'</span><span class="forecast">'+L('سبز · پیش‌بینی ۲۰۲۶ و ۲۰۲۷','Green · 2026 and 2027 forecasts')+'</span></div>')
 markup(roadmap(extend(analysis,outlook)))
 st.markdown('['+L('راهنمای بانک جهانی دربارهٔ ابزارهای سیاست نوآوری','World Bank guide to innovation policy instruments')+'](https://documents1.worldbank.org/curated/en/158861581492462334/pdf/A-Practitioner-s-Guide-to-Innovation-PolicyInstruments-to-Build-Firm-Capabilities-and-Accelerate-Technological-Catch-Up-in-Developing-Countries.pdf#page=50)')
with tabs[2]:
 st.subheader(L('اعتبارسنجی با داده‌های عمداً پنهان‌شده','Artificial missingness validation'))
 st.caption(L('آزمون فقط روی داده‌های منبع ۲۰۰۵ تا ۲۰۲۵ انجام می‌شود. برای شبیه‌سازی پیش‌بینی، شکاف پس از آخرین مشاهده را انتخاب کنید.','Only 2005–2025 source data are tested. Select a trailing gap to simulate forecasting.'))
 st.write(L('مقادیر معلوم منبع را پنهان می‌کنیم؛ چهار روش فقط با سال‌های باقی‌مانده برازش می‌شوند. از میان روش‌های مجاز، کمترین میانگین قدرمطلق خطا ملاک انتخاب است.','Known source values are hidden. Four methods use only the remaining years; the eligible method with the lowest mean absolute error is selected.'))
 co=st.radio(L('کشور آزمون','Test country'),['IRN','EGY'],format_func=country,horizontal=True,key='test_country_'+language()) or 'IRN'
 kind=st.selectbox(L('شکل شکاف','Gap pattern'),list(KINDS),format_func=lambda k:KIND_EN.get(k,k) if english else KINDS.get(k,k),key='gap_pattern_'+language()) or 'internal';length=st.slider(L('تعداد سال پنهان‌شده در هر پنجره','Years hidden in each window'),1,9,1,key='mask_length')
 if m['kind']=='derived' or code=='GII.RANK':st.info(L('یک شاخص منبع پیوسته انتخاب کنید. شاخص محاسبه‌شده از ورودی هم‌سال ساخته می‌شود و رتبه برون‌یابی نمی‌شود.','Select a continuous source indicator. Derived metrics use same-year inputs; ranks are not extrapolated.'))
 else:
  values={r['year']:r['value'] for r in series(source,code,co) if r['value'] is not None};v=select_method(values,kind,length,code)
  if not v['scores']:st.warning(L('دادهٔ کافی برای آزمون مستقل این الگو نیست.','Insufficient data for an independent test of this pattern.'))
  else:
   st.success(L('روش منتخب: ','Selected method: ')+method_name(v['method']))
   if v['match']!='matched':st.warning(L(f'آزمون دقیق این شکاف ممکن نیست؛ طول آزموده‌شده: {v["validated_length"]} سال. برای شکاف اصلی احتیاط بیشتری لازم است.',f'An exact match is unavailable. Validated length: {v["validated_length"]} year(s). Apply greater caution to the original gap.'))
   show(L(['روش','پایداری','تعداد نقطهٔ آزمون','میانگین قدرمطلق خطا','ریشهٔ میانگین مربع خطا'],['Method','Stability','Validation points','Mean absolute error','Root mean squared error']),[[method_name(s['method']),L('مجاز','Eligible') if s['stable'] else L('خارج از دامنه','Out of range'),s['validation_points'],number(s['MAE']),number(s['RMSE'])] for s in v['scores']])
   fold_options=sorted(set(r['fold'] for r in v['trials']));fold_key='mask_window_'+language()
   st.session_state[fold_key]=valid_indicator(fold_options,st.session_state.get(fold_key))
   fold=st.selectbox(L('پنجرهٔ پنهان‌سازی','Masking window'),fold_options,format_func=lambda n:L(f'پنجرهٔ {n+1}',f'Window {n+1}') if n is not None else '—',key=fold_key)
   fold=valid_indicator(fold_options,fold);tr=[r for r in v['trials'] if r['fold']==fold]
   show(L(['سال پنهان‌شده','روش','مقدار منبع','تخمین','خطای مطلق'],['Hidden year','Method','Source value','Prediction','Absolute error']),[[r['year'],method_name(r['method']),number(r['actual']),number(r['predicted']),number(r['absolute_error'])] for r in tr],{(i,3) for i in range(len(tr))})
   st.caption(L('سال‌های آموزش: ','Training years: ')+(tr[0]['training_years'] if tr else '—'))
with tabs[3]:
 st.subheader(L('دستیار تحلیل با اولاما','Analysis assistant with Ollama'))
 markup('<div class="period-note">'+L('داده‌های ۲۰۰۵ تا ۲۰۲۵ و ','Data for 2005–2025 and ')+'<span>'+L('پیش‌بینی‌های ۲۰۲۶ و ۲۰۲۷','forecasts for 2026–2027')+'</span></div>')
 question=st.text_input(L('پرسش شما','Your question'),value=L('این شاخص در ۲۰۲۵ در ایران و مصر چقدر است؟','What are the values of this indicator for Iran and Egypt in 2025?'),key='question_'+language(),max_chars=800)
 if st.button(L('بررسی و پاسخ','Analyze and answer'),type='primary'):
  result=online_assistant.prepare(data,question,code,start,end);model_result=None
  if not result['needs_model']:
   st.warning(result['fallback_short'])
  else:
   try:
    now=time.monotonic();previous=st.session_state.get('assistant_last_request',0)
    if now-previous<20 and not online_assistant.cached(result):
     raise RuntimeError(L('لطفاً برای پرسش بعدی چند لحظه صبر کنید.','Please wait briefly before submitting another question.'))
    st.session_state['assistant_last_request']=now
    with st.spinner(L('اولاما در حال تحلیل داده‌ها است…','Ollama is analyzing the evidence…')):model_result=online_assistant.answer(result)
   except Exception as exc:
    st.warning(L('پاسخ اولاما آماده نشد. ','Ollama could not produce an answer. ')+str(exc))
   if model_result:
    st.caption(L('تحلیل تولیدشده با اولاما','Analysis generated by Ollama'))
    st.markdown('<div class="answer-box '+('estimated' if result.get('compact_estimated') and not result.get('has_forecast') else '')+'">'+answer_markup(model_result['short_answer'],result)+'</div>',unsafe_allow_html=True)
with tabs[4]:
 st.subheader(L('پوشش اولیهٔ داده‌ها','Original source coverage'))
 markup(coverage_cards(source))
 st.caption(L('سهم مقادیر موجود در ۵۱ شاخص منبع طی ۲۰۰۵ تا ۲۰۲۵، پیش از تکمیل شکاف‌ها. شاخص‌های محاسبه‌شده و پیش‌بینی‌ها در این درصدها وارد نشده‌اند.','Share of available values across 51 source indicators in 2005–2025 before filling gaps. Derived indicators and forecasts are excluded.'))
 markup('<div class="road-stage"><strong>'+L('پیش‌بینی ۲۰۲۶ و ۲۰۲۷','Forecasts for 2026–2027')+'</strong><br>'+L('برای پیش‌بینی، همان چهار روش را با پنهان‌کردن انتهای سری و فقط با مقادیر منبع تا ۲۰۲۵ آزمودیم. برای هر سری، شکاف انتهایی و دو سال آینده را با یک روش از آخرین مقدار منبع تا ۲۰۲۷ محاسبه کردیم. اگر مسیر بیش از یک دامنهٔ تاریخی از کمینه یا بیشینه فاصله بگیرد، آن روش کنار می‌رود. از بین روش‌های باقی‌مانده، کمترین میانگین خطای مطلق ملاک است. چهار شاخص محاسبه‌شده از ورودی‌های پیش‌بینی‌شده به دست می‌آیند. رتبهٔ نوآوری برون‌یابی نمی‌شود.','For forecasts we tested the same four methods on trailing windows using only source values through 2025. The same method covers the trailing gap and forecasts through 2027. Paths extending more than one historical range beyond either extreme are excluded. The remaining method with the lowest mean absolute error is used. Four indicators are calculated from projected inputs. Innovation ranks are excluded.')+'</div>')
 st.subheader(L('متودولوژی؛ دادهٔ منبع و تخمین پروژه','Methodology: source values and project estimates'));s=analysis['estimation_summary']
 source_count=sum(x['kind']=='source' for x in source['catalog']);derived_count=sum(x['kind']=='derived' for x in source['catalog'])
 st.write(L(f'مجموعهٔ فعلی شامل {len(source["catalog"])} شاخص است: {source_count} شاخص منبع و {derived_count} شاخص محاسبه‌شده. از مجموع {s["estimated_values"]} مقدار تکمیلی، {s["source_estimates"]} مقدار تخمین شاخص‌های منبع و {s["derived_estimates"]} مقدار محاسبه از ورودی تخمینی است.',f'The current dataset contains {len(source["catalog"])} indicators: {source_count} source indicators and {derived_count} derived indicators. Of {s["estimated_values"]} completed values, {s["source_estimates"]} are estimates of source indicators and {s["derived_estimates"]} are calculated from estimated inputs.'))
 st.write(L('دورهٔ تاریخی ۲۰۰۵ تا ۲۰۲۵ است. مقادیر منتشرشدهٔ منبع جدا از مقادیر تکمیلی نگهداری می‌شوند.','The historical period is 2005–2025. Published source values are stored separately from completed values.'))
 for a,b in [('میانگین‌گیری وزنی: دو سر شکاف با وزن فاصله؛ در انتهای سری سه مشاهدهٔ نزدیک.','Weighted average: distance weights between observations; three nearby values at a series boundary.'),('روند محلی تعدیل‌شده: برازش خط با نزدیک‌ترین پنج مشاهده و جریمهٔ شیب.','Regularized local trend: a line fitted to the five nearest observations, with a slope penalty.'),('منحنی روند: منحنی درجهٔ دوم منظم‌شده پس از تبدیل مناسب مقادیر.','Trend curve: a regularized quadratic curve after an appropriate value transformation.'),('وضعیت پنهان: مدل سطح و شیب با فیلتر و هموارساز کالمن.','Latent state: a level-and-slope model using a Kalman filter and smoother.')]:st.write(L(a,b))
 st.write(L('برای هر کشور، شاخص، جهت و طول شکاف، مقادیر معلوم عمداً پنهان و روش مجاز دارای کمترین خطا انتخاب می‌شود. اگر آزمون هم‌طول ممکن نباشد، آزمون کوتاه‌تر صریحاً برچسب می‌خورد.','For each country, indicator, gap direction and length, known values are deliberately hidden and the eligible lowest-error method is selected. Shorter validation gaps are explicitly identified when a matched test is unavailable.'))
 st.write(L(f'آزمون بیرونی مستقل: {s["outer_validation_patterns"]} الگو، {s["outer_validation_points"]} نقطه؛ میانگین خطای مطلق نرمال‌شده {s["nested_normalized_MAE"]*100:.2f}٪ از میانگین قدرمطلق آموزش. این عدد درصد دقت یا تضمین خطای هر تخمین نیست.',f'Independent outer validation: {s["outer_validation_patterns"]} patterns, {s["outer_validation_points"]} points; normalized mean absolute error {s["nested_normalized_MAE"]*100:.2f}% of the mean absolute training value. This is not an accuracy percentage or an error guarantee for each estimate.'))
 download_report('method_report')
with tabs[5]:
 render_quiz(language(),dark)
with tabs[6]:
 st.markdown(about_page(),unsafe_allow_html=True)
for section in tabs:
 with section:markup(footer())
